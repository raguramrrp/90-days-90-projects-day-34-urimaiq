from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.schemes import Scheme

logger = logging.getLogger(__name__)

try:
    import faiss  # type: ignore
except Exception:  # pragma: no cover
    faiss = None


# Bilingual Tamil <-> English domain bridge terms to improve cross-lingual retrieval
BILINGUAL_CONCEPT_MAP: Dict[str, List[str]] = {
    "மாணவர்": ["student", "scholarship", "college", "education", "higher education", "post-matric"],
    "உதவித்தொகை": ["scholarship", "stipend", "assistance", "financial", "pension"],
    "கல்வி": ["education", "college", "school", "degree", "diploma", "student", "post-matric"],
    "விவசாயி": ["farmer", "agriculture", "crop", "land", "insurance"],
    "வேளாண்மை": ["agriculture", "farmer", "irrigation", "crop", "insurance"],
    "பயிர்": ["crop", "insurance", "farmer", "fasal bima"],
    "வீடு": ["house", "housing", "home", "concrete", "urban", "rural", "shelter"],
    "வீட்டுவசதி": ["housing", "house", "home", "urban", "rural"],
    "பெண்": ["woman", "women", "girl", "household", "higher education", "savings"],
    "மகளிர்": ["women", "household", "female", "maternity"],
    "மகப்பேறு": ["maternal", "maternity", "nutrition", "pregnant", "healthcare"],
    "முதியோர்": ["senior", "elderly", "old age", "pension", "savings"],
    "மூத்த": ["senior", "old age", "elderly", "60"],
    "ஓய்வூதியம்": ["pension", "old age", "differently abled", "unorganised"],
    "மாற்றுத்திறனாளி": ["disability", "differently abled", "udid", "pension"],
    "மருத்துவம்": ["health", "healthcare", "hospital", "insurance", "maternal", "medical"],
    "சுகாதாரம்": ["health", "healthcare", "insurance", "maternal"],
    "தொழில்": ["entrepreneur", "business", "msme", "mudra", "needs", "uyegp", "loan", "subsidy"],
    "கைவினைஞர்": ["artisan", "toolkit", "craftsperson", "skill"],
    "கடன்": ["loan", "credit", "mudra", "subsidy", "entrepreneur"],
    "வேலை": ["employment", "skill", "job", "youth", "uyegp", "career"],
    "சான்றிதழ்": ["certificate", "esevai", "e-sevai", "income", "community"],
}


@dataclass
class RankedScheme:
    scheme: Scheme
    score: float
    reasons: List[str]


class SchemeSearchEngine:
    """Hybrid bilingual keyword + semantic vector search backed by FAISS."""

    def __init__(self) -> None:
        self._scheme_ids: List[int] = []
        self._corpus_texts: List[str] = []
        self._tfidf: Optional[TfidfVectorizer] = None
        self._svd: Optional[TruncatedSVD] = None
        self._vectors: Optional[np.ndarray] = None
        self._faiss_index = None
        self._st_model = None
        self._index_version: int = 0

    def _try_load_sentence_transformer(self):
        if self._st_model is not None:
            return self._st_model
        # Only load HuggingFace model if already cached locally or explicit download is allowed
        try:
            cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
            model_folder = "models--" + settings.EMBEDDING_MODEL_NAME.replace("/", "--")
            is_cached = (cache_dir / model_folder).exists()
            if not is_cached and not settings.ALLOW_MODEL_DOWNLOAD:
                return None
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._st_model = SentenceTransformer(
                settings.EMBEDDING_MODEL_NAME,
                local_files_only=not settings.ALLOW_MODEL_DOWNLOAD,
            )
            return self._st_model
        except Exception as exc:
            logger.info("SentenceTransformer unavailable locally (%s); using TF-IDF+SVD dense index.", exc)
            return None

    @staticmethod
    def _normalize(mat: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return (mat / norms).astype("float32")

    @staticmethod
    def _expand_query(query: str) -> str:
        tokens = [query]
        q_lower = query.lower()
        for ta_term, en_terms in BILINGUAL_CONCEPT_MAP.items():
            if ta_term in query or any(t in q_lower for t in en_terms[:2]):
                tokens.extend(en_terms)
                tokens.append(ta_term)
        # Lightweight intent hints for natural language questions
        if any(w in q_lower for w in ["college", "scholarship", "study", "student", "degree", "tuition"]):
            tokens.extend(["education", "student", "higher education", "post-matric", "scholarship"])
        if any(w in q_lower for w in ["house", "home", "building", "hut", "shelter"]):
            tokens.extend(["housing", "concrete housing", "urban housing", "rural house", "pmay"])
        if any(w in q_lower for w in ["farm", "farmer", "agriculture", "crop", "land"]):
            tokens.extend(["farmer", "agriculture", "crop insurance", "income support"])
        if any(w in q_lower for w in ["elderly", "senior", "old", "60", "aged", "retire"]):
            tokens.extend(["senior citizen", "old age", "pension", "savings"])
        if any(w in q_lower for w in ["woman", "women", "girl", "entrepreneur", "business", "startup"]):
            tokens.extend(["women", "household", "entrepreneur", "needs", "uyegp", "mudra", "maternal"])
        if any(w in q_lower for w in ["hospital", "medical", "surgery", "health", "doctor", "pregnant", "maternity"]):
            tokens.extend(["healthcare", "hospital", "insurance", "maternal", "nutrition"])
        if any(w in q_lower for w in ["disabled", "disability", "handicapped", "udid"]):
            tokens.extend(["disability", "differently abled", "pension", "udid"])
        if any(w in q_lower for w in ["artisan", "carpenter", "potter", "tailor", "craft", "toolkit"]):
            tokens.extend(["artisan", "toolkit", "craftsperson", "skill"])
        return " ".join(tokens)

    @staticmethod
    def _scheme_document_text(scheme: Scheme) -> str:
        ta_text = ""
        for tr in scheme.translations:
            if tr.language_code == "ta" and tr.review_status == "verified":
                ta_text = " ".join(
                    [tr.short_title, tr.description, tr.eligibility_summary, tr.benefits_summary]
                )
        dept = scheme.department.name_en if scheme.department else ""
        dept_ta = scheme.department.name_ta if scheme.department else ""
        cat = scheme.category.name_en if scheme.category else ""
        cat_ta = scheme.category.name_ta if scheme.category else ""
        groups = " ".join(scheme.beneficiary_groups or [])
        return " ".join(
            filter(
                None,
                [
                    scheme.official_name,
                    scheme.short_title,
                    scheme.description,
                    scheme.eligibility_summary,
                    scheme.benefits_summary,
                    scheme.occupation_requirements or "",
                    scheme.education_requirements or "",
                    scheme.income_requirements or "",
                    scheme.age_requirements or "",
                    dept,
                    dept_ta,
                    cat,
                    cat_ta,
                    scheme.government_level,
                    scheme.state_applicability,
                    groups,
                    ta_text,
                ],
            )
        )

    def rebuild_index(self, db: Session) -> None:
        schemes = (
            db.query(Scheme)
            .filter(
                Scheme.is_deleted.is_(False),
                Scheme.is_published.is_(True),
                Scheme.verification_status == "verified",
            )
            .options(
                joinedload(Scheme.department),
                joinedload(Scheme.category),
                joinedload(Scheme.translations),
            )
            .all()
        )
        self._scheme_ids = [s.id for s in schemes]
        self._corpus_texts = [self._scheme_document_text(s) for s in schemes]

        if not self._corpus_texts:
            self._vectors = None
            self._faiss_index = None
            return

        st = self._try_load_sentence_transformer()
        if st is not None:
            raw_vecs = st.encode(self._corpus_texts, convert_to_numpy=True)
            self._vectors = self._normalize(np.asarray(raw_vecs, dtype="float32"))
        else:
            # Deterministic local bilingual word n-gram TF-IDF + SVD dense projection
            self._tfidf = TfidfVectorizer(
                analyzer="word",
                token_pattern=r"(?u)[\w\u0B80-\u0BFF]{2,}",
                ngram_range=(1, 2),
                min_df=1,
                sublinear_tf=True,
            )
            tfidf_mat = self._tfidf.fit_transform(self._corpus_texts)
            n_components = min(64, max(2, tfidf_mat.shape[0] - 1), tfidf_mat.shape[1])
            if tfidf_mat.shape[0] >= 3 and n_components >= 2:
                self._svd = TruncatedSVD(n_components=n_components, random_state=42)
                dense = self._svd.fit_transform(tfidf_mat)
            else:
                self._svd = None
                dense = tfidf_mat.toarray()
            self._vectors = self._normalize(np.asarray(dense, dtype="float32"))

        if faiss is not None and self._vectors is not None and self._vectors.shape[0] > 0:
            dim = self._vectors.shape[1]
            idx = faiss.IndexFlatIP(dim)
            idx.add(self._vectors)
            self._faiss_index = idx
        else:
            self._faiss_index = None
        self._index_version += 1

    def _encode_query(self, query_text: str) -> Optional[np.ndarray]:
        if self._vectors is None or len(self._scheme_ids) == 0:
            return None
        expanded = self._expand_query(query_text)
        st = self._try_load_sentence_transformer()
        if st is not None and self._tfidf is None:
            q_vec = st.encode([expanded], convert_to_numpy=True)
            return self._normalize(np.asarray(q_vec, dtype="float32"))
        if self._tfidf is not None:
            q_mat = self._tfidf.transform([expanded])
            if q_mat.nnz == 0:
                return None
            q_dense = self._svd.transform(q_mat) if self._svd is not None else q_mat.toarray()
            return self._normalize(np.asarray(q_dense, dtype="float32"))
        return None

    def search(
        self,
        db: Session,
        *,
        query: str = "",
        category_slug: Optional[str] = None,
        government_level: Optional[str] = None,
        state: Optional[str] = None,
        district: Optional[str] = None,
        department_id: Optional[int] = None,
        occupation: Optional[str] = None,
        age_group: Optional[str] = None,
        income_max: Optional[float] = None,
        education: Optional[str] = None,
        sort_by: str = "relevance",
        include_unverified: bool = False,
    ) -> List[RankedScheme]:
        q = db.query(Scheme).filter(Scheme.is_deleted.is_(False))
        if not include_unverified:
            q = q.filter(Scheme.is_published.is_(True), Scheme.verification_status == "verified")
        q = q.options(
            joinedload(Scheme.department),
            joinedload(Scheme.category),
            joinedload(Scheme.translations),
            joinedload(Scheme.eligibility_rules),
        )
        candidates = q.all()

        if not self._scheme_ids or len(self._scheme_ids) != len(candidates):
            self.rebuild_index(db)

        # Compute semantic scores via FAISS if query provided
        sem_scores: Dict[int, float] = {}
        clean_query = (query or "").strip()
        if clean_query and self._vectors is not None and len(self._scheme_ids) > 0:
            q_vec = self._encode_query(clean_query)
            if q_vec is not None:
                if self._faiss_index is not None:
                    dists, idxs = self._faiss_index.search(q_vec, len(self._scheme_ids))
                    for dist, idx_pos in zip(dists[0], idxs[0]):
                        if 0 <= idx_pos < len(self._scheme_ids):
                            sem_scores[self._scheme_ids[idx_pos]] = float(max(0.0, dist))
                else:
                    sims = (self._vectors @ q_vec.T).ravel()
                    for sid, sim in zip(self._scheme_ids, sims):
                        sem_scores[sid] = float(max(0.0, sim))

        expanded_terms = set(re.findall(r"[\w\u0B80-\u0BFF]{2,}", self._expand_query(clean_query).lower())) if clean_query else set()
        raw_terms = set(re.findall(r"[\w\u0B80-\u0BFF]{2,}", clean_query.lower())) if clean_query else set()

        ranked: List[RankedScheme] = []
        for s in candidates:
            reasons: List[str] = []

            # Hard structured filters
            if category_slug and (not s.category or s.category.slug != category_slug):
                continue
            if government_level and s.government_level != government_level:
                continue
            if department_id and s.department_id != department_id:
                continue
            if state:
                st_lower = state.lower()
                app_lower = s.state_applicability.lower()
                if st_lower not in app_lower and "all india" not in app_lower:
                    continue
            if district and s.district_applicability:
                if district.lower() not in s.district_applicability.lower():
                    continue
            if occupation:
                occ_haystack = " ".join(
                    [
                        s.occupation_requirements or "",
                        " ".join(s.beneficiary_groups or []),
                        s.eligibility_summary,
                        s.description,
                    ]
                ).lower()
                if occupation.lower() not in occ_haystack and "all" not in (s.occupation_requirements or "").lower():
                    continue
            if education:
                edu_haystack = " ".join(
                    [s.education_requirements or "", s.eligibility_summary, s.description]
                ).lower()
                if education.lower() not in edu_haystack:
                    continue
            if age_group:
                ag = age_group.lower()
                age_text = (s.age_requirements or "").lower()
                if ag == "senior" and not any(k in age_text for k in ["60", "senior", "old"]):
                    continue
                if ag == "youth" and not any(k in age_text + " " + s.eligibility_summary.lower() for k in ["18", "21", "student", "youth", "college"]):
                    continue
            if income_max is not None:
                # Filter out schemes whose income cap is strictly below income_max if rule exists
                excluded = False
                for rule in s.eligibility_rules:
                    if rule.field_name == "annual_income" and rule.operator == "lte":
                        cap = float(rule.expected_value.get("value", 0))
                        if cap > 0 and income_max > cap:
                            excluded = True
                            break
                if excluded:
                    continue

            if category_slug and s.category:
                reasons.append(f"Category: {s.category.name_en}")
            if state:
                reasons.append(f"Applicable in {s.state_applicability}")
            if government_level:
                reasons.append(f"Government level: {s.government_level.title()}")

            doc_text = self._scheme_document_text(s).lower()
            kw_score = 0.0
            matched_words: List[str] = []
            if clean_query:
                for term in raw_terms:
                    if term in doc_text:
                        kw_score += 0.35
                        matched_words.append(term)
                for term in expanded_terms - raw_terms:
                    if term in doc_text:
                        kw_score += 0.12
                sem = sem_scores.get(s.id, 0.0)
                total_score = round(min(1.0, (0.55 * sem) + min(0.45, kw_score)), 4)

                # Never return irrelevant schemes merely to fill the screen
                if total_score < 0.14 and not matched_words:
                    continue

                if matched_words:
                    reasons.insert(0, f"Matches terms: {', '.join(matched_words[:4])}")
                elif sem >= 0.2:
                    reasons.insert(0, "Matches your query intent across scheme details")
            else:
                total_score = 1.0 if s.verification_status == "verified" else 0.7

            if s.verification_status == "verified":
                reasons.append("Verified official government source")

            ranked.append(RankedScheme(scheme=s, score=total_score, reasons=reasons))

        if sort_by == "recent":
            ranked.sort(
                key=lambda r: (
                    r.scheme.last_verified_date.toordinal() if r.scheme.last_verified_date else 0,
                    r.score,
                ),
                reverse=True,
            )
        elif sort_by == "alphabetical":
            ranked.sort(key=lambda r: r.scheme.short_title.lower())
        else:
            ranked.sort(key=lambda r: (r.score, r.scheme.verification_status == "verified"), reverse=True)

        return ranked


search_engine = SchemeSearchEngine()

from __future__ import annotations

from typing import Dict, List, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.schemes import Scheme
from app.search.engine import search_engine


def answer_citizen_question(
    db: Session,
    *,
    question: str,
    language: str = "en",
    scheme_id: Optional[int] = None,
) -> Dict:
    """Retrieval-based bilingual assistant grounded strictly in verified scheme records.

    Separates verified official information from general guidance, cites official URLs
    and verification dates, and explicitly states when information is unavailable.
    """
    q_lower = question.lower()
    schemes_matched: List[Scheme] = []

    if scheme_id is not None:
        target = (
            db.query(Scheme)
            .filter(
                Scheme.id == scheme_id,
                Scheme.is_deleted.is_(False),
                Scheme.is_published.is_(True),
                Scheme.verification_status == "verified",
            )
            .options(
                joinedload(Scheme.department),
                joinedload(Scheme.documents),
                joinedload(Scheme.translations),
                joinedload(Scheme.eligibility_rules),
            )
            .first()
        )
        if target:
            schemes_matched = [target]

    if not schemes_matched:
        ranked = search_engine.search(db, query=question)
        schemes_matched = [r.scheme for r in ranked[:3]]
        # Ensure documents and rules are loaded
        if schemes_matched:
            ids = [s.id for s in schemes_matched]
            loaded = (
                db.query(Scheme)
                .filter(Scheme.id.in_(ids))
                .options(
                    joinedload(Scheme.department),
                    joinedload(Scheme.documents),
                    joinedload(Scheme.translations),
                    joinedload(Scheme.eligibility_rules),
                )
                .all()
            )
            by_id = {s.id: s for s in loaded}
            schemes_matched = [by_id[i] for i in ids if i in by_id]

    if not schemes_matched:
        if language == "ta":
            return {
                "found": False,
                "official_summary": "உங்கள் கேள்விக்குப் பொருந்தக்கூடிய சரிபார்க்கப்பட்ட திட்டத் தகவல் தற்போது தரவுத்தளத்தில் கிடைக்கவில்லை.",
                "general_guidance": "தயவுசெய்து 'திட்டங்களைக் கண்டறிய' (Discover) பக்கத்தில் வேறு சொற்களைப் பயன்படுத்தித் தேடவும் அல்லது தமிழ்நாடு அரசு (tn.gov.in) மற்றும் myscheme.gov.in இணையதளங்களைப் பார்க்கவும்.",
                "citations": [],
                "disclaimer": "இது தகவல் உதவி மட்டுமே; அதிகாரப்பூர்வ தகுதி முடிவு அல்ல.",
            }
        return {
            "found": False,
            "official_summary": "No verified scheme records in URIMAIQ matched your specific question.",
            "general_guidance": "Try refining your query in the Discover page (e.g., 'student scholarship', 'farmer', 'housing', or 'pension'), or consult tn.gov.in and myscheme.gov.in directly.",
            "citations": [],
            "disclaimer": "URIMAIQ provides informational retrieval only and does not issue official eligibility decisions or submit applications.",
        }

    is_docs_q = any(w in q_lower for w in ["document", "proof", "certificate", "ஆவண", "சான்றிதழ்"])
    is_apply_q = any(w in q_lower for w in ["apply", "how to", "portal", "விண்ணப்ப", "எப்படி"])
    is_elig_q = any(w in q_lower for w in ["eligib", "who can", "income", "age", "தகுதி", "வயது", "வருமானம்"])
    is_compare_q = any(w in q_lower for w in ["compare", "difference", "vs", "ஒப்பி"])

    citations = []
    official_blocks: List[str] = []

    for s in schemes_matched:
        ta = next(
            (t for t in s.translations if t.language_code == "ta" and t.review_status == "verified"),
            None,
        )
        title = ta.short_title if (language == "ta" and ta and ta.short_title) else s.short_title
        elig = ta.eligibility_summary if (language == "ta" and ta and ta.eligibility_summary) else s.eligibility_summary
        ben = ta.benefits_summary if (language == "ta" and ta and ta.benefits_summary) else s.benefits_summary
        proc = ta.application_process if (language == "ta" and ta and ta.application_process) else s.application_process
        dept = (s.department.name_ta or s.department.name_en) if (language == "ta" and s.department) else (s.department.name_en if s.department else "")

        docs_list = [
            (d.document_name_ta or d.document_name_en) if language == "ta" else d.document_name_en
            for d in s.documents
        ]
        docs_text = ", ".join(docs_list) if docs_list else ("அதிகாரப்பூர்வ இணையதளத்தில் சரிபார்க்கவும்" if language == "ta" else "Verify document list on official portal")

        if language == "ta":
            parts = [f"• {title} ({dept}):"]
            if is_docs_q:
                parts.append(f"தேவையான ஆவணங்கள்: {docs_text}.")
            elif is_apply_q:
                parts.append(f"விண்ணப்பிக்கும் முறை: {proc}")
            elif is_elig_q:
                parts.append(f"தகுதி விவரம்: {elig}")
            else:
                parts.append(f"நன்மைகள்: {ben} | தகுதி: {elig}")
            official_blocks.append(" ".join(parts))
        else:
            parts = [f"• {title} ({dept}):"]
            if is_docs_q:
                parts.append(f"Verified required documents: {docs_text}.")
            elif is_apply_q:
                parts.append(f"Application process: {proc}")
            elif is_elig_q:
                parts.append(f"Eligibility summary: {elig}")
            else:
                parts.append(f"Benefits: {ben} | Eligibility: {elig}")
            official_blocks.append(" ".join(parts))

        citations.append(
            {
                "scheme_id": s.id,
                "scheme_title": title,
                "source_url": s.official_information_url,
                "last_verified_date": s.last_verified_date.isoformat() if s.last_verified_date else None,
            }
        )

    if language == "ta":
        guidance = (
            "இத்திட்டங்களை ஒப்பிட 'Compare' பக்கத்தையும், உங்கள் தனிப்பட்ட தகுதியைச் சரிபார்க்க 'Eligibility' பக்கத்தையும் பயன்படுத்தலாம்."
            if is_compare_q
            else "இவை சரிபார்க்கப்பட்ட திட்ட ஆவணங்களிலிருந்து எடுக்கப்பட்ட அதிகாரப்பூர்வ சுருக்கங்கள். விண்ணப்பிக்கும் முன் அதிகாரப்பூர்வ இணையதளத்தில் இறுதி விவரங்களை உறுதிப்படுத்தவும்."
        )
        disclaimer = "குறிப்பு: URIMAIQ நேரடியாக அரசு விண்ணப்பங்களைச் சமர்ப்பிக்காது அல்லது அதிகாரப்பூர்வ ஒப்புதல் வழங்காது."
    else:
        guidance = (
            "You can open the Compare page to view verified differences side-by-side and export a PDF summary."
            if is_compare_q
            else "You can run an informational Eligibility Check or open the Scheme Detail page for the complete document checklist."
        )
        disclaimer = "Informational guidance only: URIMAIQ does not make official eligibility decisions or submit government applications."

    return {
        "found": True,
        "official_summary": "\n".join(official_blocks),
        "general_guidance": guidance,
        "citations": citations,
        "disclaimer": disclaimer,
    }

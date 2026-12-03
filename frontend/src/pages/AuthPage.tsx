import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useApp } from "../contexts/AppContext";
import { getText } from "../translations/dictionary";
import { User } from "../types";

export const AuthPage: React.FC = () => {
  const { language, setAuthSession } = useApp();
  const t = getText(language);
  const navigate = useNavigate();

  const [mode, setMode] = useState<"login" | "register" | "reset">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    try {
      if (mode === "login") {
        const res = await api.post<{ access_token: string; user: User }>("/auth/login", {
          email,
          password,
        });
        setAuthSession(res.access_token, res.user);
        navigate("/");
      } else if (mode === "register") {
        const res = await api.post<{ access_token: string; user: User }>("/auth/register", {
          email,
          password,
          full_name: fullName,
          preferred_language: language,
          state: "Tamil Nadu",
        });
        setAuthSession(res.access_token, res.user);
        navigate("/my-benefits");
      } else {
        if (!resetToken) {
          const res = await api.post<{ message: string; local_dev_reset_token?: string }>(
            "/auth/password-reset/request",
            { email }
          );
          setInfo(
            res.local_dev_reset_token
              ? `${res.message} Local reset token: ${res.local_dev_reset_token}`
              : res.message
          );
        } else {
          const res = await api.post<{ message: string }>("/auth/password-reset/confirm", {
            token: resetToken,
            new_password: newPassword,
          });
          setInfo(res.message);
          setMode("login");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    }
  };

  return (
    <div className="max-w-md mx-auto my-8 bg-white border border-[#DFE8F2] rounded-2xl p-6 space-y-4">
      <div className="flex gap-2 border-b border-[#DFE8F2] pb-3 text-xs font-semibold">
        <button
          type="button"
          onClick={() => setMode("login")}
          className={`px-3 py-1.5 rounded-lg ${
            mode === "login" ? "bg-[#12345B] text-white" : "text-[#63758A]"
          }`}
        >
          {t.auth.signIn}
        </button>
        <button
          type="button"
          onClick={() => setMode("register")}
          className={`px-3 py-1.5 rounded-lg ${
            mode === "register" ? "bg-[#12345B] text-white" : "text-[#63758A]"
          }`}
        >
          {t.auth.register}
        </button>
        <button
          type="button"
          onClick={() => setMode("reset")}
          className={`px-3 py-1.5 rounded-lg ${
            mode === "reset" ? "bg-[#12345B] text-white" : "text-[#63758A]"
          }`}
        >
          Reset Password
        </button>
      </div>

      {error && <div className="text-xs text-[#CE4D4D] bg-red-50 px-3 py-2 rounded-lg">{error}</div>}
      {info && <div className="text-xs text-[#15966B] bg-[#E8F7F3] px-3 py-2 rounded-lg">{info}</div>}

      <form onSubmit={handleSubmit} className="space-y-3 text-xs">
        {mode === "register" && (
          <div>
            <label className="block font-semibold text-[#12345B] mb-1">{t.auth.fullName}</label>
            <input
              required
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC]"
            />
          </div>
        )}

        <div>
          <label className="block font-semibold text-[#12345B] mb-1">{t.auth.email}</label>
          <input
            required
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC]"
          />
        </div>

        {mode !== "reset" && (
          <div>
            <label className="block font-semibold text-[#12345B] mb-1">{t.auth.password}</label>
            <input
              required
              type="password"
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC]"
            />
          </div>
        )}

        {mode === "reset" && (
          <>
            <div>
              <label className="block font-semibold text-[#12345B] mb-1">
                Reset Token (leave blank first to request one)
              </label>
              <input
                type="text"
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC]"
              />
            </div>
            {resetToken && (
              <div>
                <label className="block font-semibold text-[#12345B] mb-1">New Password</label>
                <input
                  required
                  type="password"
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-[#DFE8F2] bg-[#F5F8FC]"
                />
              </div>
            )}
          </>
        )}

        <button
          type="submit"
          className="w-full py-2.5 rounded-xl bg-[#12345B] hover:bg-[#1768A5] text-white font-semibold"
        >
          {mode === "login"
            ? t.auth.signIn
            : mode === "register"
              ? t.auth.register
              : resetToken
                ? "Confirm New Password"
                : "Request Reset Token"}
        </button>
      </form>
    </div>
  );
};

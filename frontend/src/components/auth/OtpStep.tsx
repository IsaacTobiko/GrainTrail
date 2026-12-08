"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { post } from "../../lib/api";
import { buttonClass, inputClass } from "./styles";

type Props = {
  phone: string;
  onBack: () => void;
  onNewUser: (signupToken: string) => void;
};

type VerifyOut = {
  status: "logged_in" | "new_user";
  signup_token: string | null;
};

export default function OtpStep({ phone, onBack, onNewUser }: Props) {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    const code = String(new FormData(event.currentTarget).get("code"));
    try {
      const res = await post<VerifyOut>("/auth/verify-otp", { phone, code });
      if (res.status === "logged_in") {
        router.push("/dashboard");
        setLoading(false);
        return;
      }
      if (res.signup_token) {
        onNewUser(res.signup_token);
        return;
      }
      setError("Something went wrong");
      setLoading(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <p className="text-sm text-muted">
        Enter the 6 digit code sent to {phone}.
      </p>
      <input
        name="code"
        required
        inputMode="numeric"
        maxLength={6}
        minLength={6}
        placeholder="123456"
        className={inputClass}
      />
      {error && <p className="text-sm text-danger">{error}</p>}
      <button type="submit" disabled={loading} className={buttonClass}>
        {loading ? "Checking..." : "Verify"}
      </button>
      <button
        type="button"
        onClick={onBack}
        className="w-full text-sm text-muted hover:text-snow"
      >
        Use a different number
      </button>
    </form>
  );
}

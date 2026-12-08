"use client";

import { useState } from "react";
import { type Role } from "./RolePicker";
import { post } from "../../lib/api";
import { buttonClass, inputClass } from "./styles";

type Props = {
  role: Role;
  signupToken: string;
  phone: string;
  onDone: () => void;
  onBack: () => void;
};

export default function SignupForm({
  role,
  signupToken,
  phone,
  onDone,
  onBack,
}: Props) {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    const data = new FormData(event.currentTarget);
    try {
      await post("/auth/complete-signup", {
        signup_token: signupToken,
        first_name: data.get("first_name"),
        last_name: data.get("last_name"),
        role,
      });
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <button
        type="button"
        onClick={onBack}
        className="text-sm text-muted hover:text-snow"
      >
        ← Change role ({role})
      </button>
      <p className="text-sm text-muted">Verified: {phone}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        <input
          name="first_name"
          required
          placeholder="First name"
          className={inputClass}
        />
        <input
          name="last_name"
          required
          placeholder="Last name"
          className={inputClass}
        />
      </div>
      <label className="flex items-start gap-2 text-xs text-muted">
        <input
          type="checkbox"
          name="terms"
          required
          className="mt-0.5 accent-[#22c55e]"
        />
        <span>I agree to the Terms of Service and Privacy Policy.</span>
      </label>
      {error && <p className="text-sm text-danger">{error}</p>}
      <button type="submit" disabled={loading} className={buttonClass}>
        {loading ? "Creating..." : "Create account"}
      </button>
    </form>
  );
}

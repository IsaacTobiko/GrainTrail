"use client";

import { useState } from "react";
import PhoneField from "./PhoneField";
import { post } from "../../lib/api";
import { normalizePhone } from "../../lib/phone";
import { buttonClass } from "./styles";

export default function PhoneStep({
  onSent,
}: {
  onSent: (phone: string) => void;
}) {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    const data = new FormData(event.currentTarget);
    const full = normalizePhone(
      String(data.get("prefix")),
      String(data.get("phone")),
    );
    try {
      await post("/auth/start", { phone: full });
      onSent(full);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <label className="block text-sm text-muted">Phone number</label>
      <PhoneField />
      {error && <p className="text-sm text-danger">{error}</p>}
      <button type="submit" disabled={loading} className={buttonClass}>
        {loading ? "Sending..." : "Continue"}
      </button>
    </form>
  );
}

"use client";

import { useState } from "react";
import PhoneStep from "./PhoneStep";
import OtpStep from "./OtpStep";
import RolePicker, { type Role } from "./RolePicker";
import SignupForm from "./SignupForm";

type Step = "phone" | "code" | "role" | "details";

const TEXT: Record<Step, { title: string; subtitle: string }> = {
  phone: {
    title: "Welcome to GrainTrail",
    subtitle: "Enter your phone number to log in or create an account.",
  },
  code: {
    title: "Verify your number",
    subtitle: "We sent you a 6 digit code.",
  },
  role: {
    title: "Choose your path",
    subtitle: "Select how you'll use GrainTrail.",
  },
  details: { title: "Almost done", subtitle: "Tell us your name to finish." },
};

export default function AuthCard() {
  const [step, setStep] = useState<Step>("phone");
  const [phone, setPhone] = useState("");
  const [signupToken, setSignupToken] = useState("");
  const [role, setRole] = useState<Role | null>(null);
  const [notice, setNotice] = useState("");

  return (
    <section className="mx-auto flex w-full max-w-md flex-col justify-center gap-8 p-6 sm:p-8 md:p-12">
      <p className="anim-fade-in text-center font-display text-2xl font-extrabold tracking-tight text-snow md:hidden">
        Grain<span className="text-lime">Trail</span>
      </p>

      <div key={step} className="text-center">
        <h1 className="anim-fade-up font-display text-2xl font-semibold [--delay:100ms] sm:text-3xl">
          {TEXT[step].title}
        </h1>
        <p className="anim-fade-up mt-2 text-sm text-muted [--delay:200ms]">
          {TEXT[step].subtitle}
        </p>
        {notice && step === "phone" && (
          <p className="mt-2 text-sm text-gold">{notice}</p>
        )}
      </div>

      <div key={`${step}-body`} className="anim-fade-up [--delay:300ms]">
        {step === "phone" && (
          <PhoneStep
            onSent={(p) => {
              setPhone(p);
              setNotice("");
              setStep("code");
            }}
          />
        )}
        {step === "code" && (
          <OtpStep
            phone={phone}
            onBack={() => setStep("phone")}
            onNewUser={(token) => {
              setSignupToken(token);
              setStep("role");
            }}
          />
        )}
        {step === "role" && (
          <RolePicker
            onSelect={(r) => {
              setRole(r);
              setStep("details");
            }}
          />
        )}
        {step === "details" && role && (
          <SignupForm
            role={role}
            signupToken={signupToken}
            phone={phone}
            onBack={() => setStep("role")}
            onDone={() => {
              setRole(null);
              setSignupToken("");
              setNotice("Account created. Log in to continue.");
              setStep("phone");
            }}
          />
        )}
      </div>
    </section>
  );
}

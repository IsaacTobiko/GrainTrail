import AuthCard from "@/components/auth/AuthCard";
import AuthHero from "@/components/auth/AuthHero";

export default function AuthPage() {
  return (
    <main className="min-h-dvh bg-card">
      <div className="mx-auto grid min-h-dvh w-full max-w-[1920px] md:grid-cols-2">
        <AuthHero />
        <AuthCard />
      </div>
    </main>
  );
}

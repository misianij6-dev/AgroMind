import { useState, type FormEvent } from "react";
import { Button, ErrorNotice, Field, Notice, PageHeader, Panel, Select } from "../../components/common/ui";
import { useAuth } from "../../context/AuthContext";
import { api } from "../../services/api";
import type { User } from "../../types";

export default function Settings() {
  const { user, setUser, setSession, logout } = useAuth();
  const [p, setP] = useState({ name: user?.name ?? "", phone: user?.phone ?? "", county: user?.county ?? "", user_type: user?.user_type ?? "smallholder" });
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [msg, setMsg] = useState<{ ok?: string; err?: string; pwOk?: string; pwErr?: string }>({});
  const [busy, setBusy] = useState<string | null>(null);

  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy("p");
    setMsg({});
    try {
      setUser(await api<User>("/users/me", { method: "PUT", json: { ...p, phone: p.phone || null, county: p.county || null } }));
      setMsg({ ok: "Profile saved" });
    } catch (err) { setMsg({ err: (err as Error).message }); } finally { setBusy(null); }
  }
  async function changePw(e: FormEvent) {
    e.preventDefault();
    setBusy("pw");
    setMsg({});
    try {
      const r = await api<{ access_token: string; user: User }>("/users/me/password", { method: "POST", json: pw });
      setSession(r.access_token, r.user);
      setPw({ current_password: "", new_password: "" });
      setMsg({ pwOk: "Password changed. You've been signed out on your other devices." });
    } catch (err) { setMsg({ pwErr: (err as Error).message }); } finally { setBusy(null); }
  }

  async function signOutEverywhere() {
    if (!confirm("Sign out on every device, including this one?")) return;
    setBusy("all");
    try {
      await api("/users/me/sign-out-everywhere", { method: "POST" });
      logout();
    } catch (err) { setMsg({ pwErr: (err as Error).message }); setBusy(null); }
  }

  return (
    <>
      <PageHeader title="Settings" intro="Your profile, password and sign-in sessions." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Profile">
          <form onSubmit={save} className="space-y-4">
            {msg.ok && <Notice tone="success" title={msg.ok} />}
            <ErrorNotice error={msg.err ?? null} />
            <Field label="Full name" required value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} />
            <Field label="Email" value={user?.email ?? ""} disabled hint="Email can't be changed." />
            <Field label="Phone" type="tel" value={p.phone} onChange={(e) => setP({ ...p, phone: e.target.value })} />
            <Field label="County" value={p.county} onChange={(e) => setP({ ...p, county: e.target.value })} />
            <Select label="I am a" value={p.user_type} onChange={(e) => setP({ ...p, user_type: e.target.value })}>
              <option value="smallholder">Smallholder farmer</option><option value="commercial">Commercial farmer</option>
              <option value="extension_officer">Extension officer</option><option value="researcher">Researcher or student</option><option value="other">Other</option>
            </Select>
            <Button type="submit" busy={busy === "p"}>Save profile</Button>
          </form>
        </Panel>
        <Panel title="Password">
          <form onSubmit={changePw} className="space-y-4">
            {msg.pwOk && <Notice tone="success" title={msg.pwOk} />}
            <ErrorNotice error={msg.pwErr ?? null} />
            <Field label="Current password" type="password" autoComplete="current-password" required value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
            <Field label="New password" type="password" autoComplete="new-password" required minLength={8} value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} hint="At least 8 characters, mixing letters with numbers or symbols." />
            <Button type="submit" busy={busy === "pw"}>Change password</Button>
          </form>
        </Panel>
        <Panel title="Sign-in sessions" className="lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-xl text-ink-soft">Lost a phone, or signed in on a shared computer? End every session at once. You'll need to sign in again here too.</p>
            <Button variant="danger" busy={busy === "all"} onClick={signOutEverywhere}>Sign out on all devices</Button>
          </div>
        </Panel>
        <Panel title="Your data" className="lg:col-span-2">
          <p>Your farms, soil records and results are visible only to you (and system administrators for support). Leaf photos are stored to show your history and are not used to train models without separate consent.</p>
        </Panel>
      </div>
    </>
  );
}

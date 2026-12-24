import { FormEvent, StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

function Illustration() {
  return (
    <svg className="illustration" viewBox="0 0 520 480" aria-label="Xavfsiz kirish">
      <g fill="#c7f2c2" stroke="#83c875" strokeWidth="3"><rect x="55" y="210" width="155" height="58" rx="29" /><rect x="55" y="290" width="155" height="58" rx="29" /></g>
      <g fill="#fff"><circle cx="85" cy="239" r="7" /><circle cx="85" cy="319" r="7" /><rect x="108" y="232" width="82" height="14" rx="7" /><rect x="108" y="312" width="82" height="14" rx="7" /></g>
      <rect x="210" y="160" width="150" height="245" rx="18" fill="#f39a25" stroke="#d97706" strokeWidth="3" />
      <circle cx="285" cy="220" r="28" fill="#fff" /><circle cx="285" cy="210" r="13" fill="#263248" /><path d="M263 239c4-18 40-18 44 0" fill="#263248" />
      <g fill="#fff"><rect x="235" y="278" width="100" height="16" rx="8" /><rect x="235" y="315" width="78" height="16" rx="8" /><rect x="235" y="352" width="55" height="16" rx="8" /></g>
      <g fill="#a78bfa" stroke="#7c66db" strokeWidth="4"><circle cx="405" cy="190" r="54" /><circle cx="405" cy="190" r="20" fill="#fff" /></g>
    </svg>
  );
}

function Login({ onLogin }: { onLogin: () => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true); setError("");
    try {
      const response = await fetch(`${API}/api/v1/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kirishda xatolik");
      localStorage.setItem("access_token", data.access_token); localStorage.setItem("refresh_token", data.refresh_token);
      onLogin();
    } catch (err) { setError(err instanceof Error ? err.message : "Kirishda xatolik"); }
    finally { setLoading(false); }
  }

  return <main className="login-page">
    <section className="login-art"><Illustration /></section>
    <section className="login-panel"><form className="login-form" onSubmit={submit}>
      <h1>Kirish</h1><label htmlFor="email">Login</label>
      <input id="email" value={email} onChange={e => setEmail(e.target.value)} required />
      <label htmlFor="password">Parol</label>
      <div className="password-field"><input id="password" type={showPassword ? "text" : "password"} value={password} onChange={e => setPassword(e.target.value)} required /><button type="button" onClick={() => setShowPassword(v => !v)}>{showPassword ? "Yashirish" : "Ko'rish"}</button></div>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="submit" disabled={loading}>{loading ? "Kutilmoqda..." : "Kirish"}</button>
    </form></section>
  </main>;
}

function authHeaders() {
  return { Authorization: `Bearer ${localStorage.getItem("access_token") || ""}` };
}

function State({ loading, error, empty }: { loading?: boolean; error?: string; empty?: boolean }) {
  if (loading) return <p className="state">Yuklanmoqda...</p>;
  if (error) return <p className="error" role="alert">{error}</p>;
  if (empty) return <p className="state">Ma'lumot topilmadi.</p>;
  return null;
}

function Protected() {
  const [view, setView] = useState<"dashboard" | "groups" | "lesson" | "teacher" | "progress" | "shop" | "payments" | "admin" | "extra" | "notifications" | "settings">("dashboard");
  const [dashboard, setDashboard] = useState<any>(null);
  const [groups, setGroups] = useState<any[]>([]);
  const [groupLessons, setGroupLessons] = useState<any[]>([]);
  const [lesson, setLesson] = useState<any>(null);
  const [materials, setMaterials] = useState<any[]>([]);
  const [activeGroupLessonId, setActiveGroupLessonId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [roles, setRoles] = useState<string[]>([]);
  const [teacherGroups, setTeacherGroups] = useState<any[]>([]);
  const [teacherSubmissions, setTeacherSubmissions] = useState<any[]>([]);
  const [exams, setExams] = useState<any[]>([]);
  const [balance, setBalance] = useState<any>(null);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [rankings, setRankings] = useState<any[]>([]);
  const [shopItems, setShopItems] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [extraCourses, setExtraCourses] = useState<any[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [settings, setSettings] = useState<any>(null);

  async function request(path: string, options?: RequestInit) {
    const response = await fetch(`${API}${path}`, options);
    if (!response.ok) throw new Error(await response.text());
    return response.json();
  }

  useEffect(() => {
    request("/api/v1/auth/me", { headers: authHeaders() }).then((me) => {
      setRoles(me.roles);
      if (me.roles.includes("teacher")) {
        setView("teacher");
        void openTeacher();
      } else if (me.roles.includes("admin")) {
        setView("admin");
        setLoading(false);
      } else {
        setLoading(true);
        request("/api/v1/dashboard", { headers: authHeaders() }).then(setDashboard).catch(e => setError(e.message)).finally(() => setLoading(false));
      }
    }).catch(e => setError(e.message));
  }, []);

  async function openTeacher() {
    setView("teacher"); setLoading(true); setError("");
    try {
      setTeacherGroups(await request("/api/v1/teacher/groups", { headers: authHeaders() }));
      setExams(await request("/api/v1/exams", { headers: authHeaders() }));
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openProgress() {
    setView("progress"); setLoading(true); setError("");
    try {
      setBalance(await request("/api/v1/progress/balance", { headers: authHeaders() }));
      setTransactions(await request("/api/v1/progress/transactions", { headers: authHeaders() }));
      setRankings(await request("/api/v1/rankings?scope=all&period=weekly", { headers: authHeaders() }));
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openShop() {
    setView("shop"); setLoading(true); setError("");
    try { setShopItems(await request("/api/v1/shop/items", { headers: authHeaders() })); }
    catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openPayments() {
    setView("payments"); setLoading(true); setError("");
    try {
      setPayments(await request("/api/v1/payments", { headers: authHeaders() }));
      setSchedules(await request("/api/v1/payment-schedules", { headers: authHeaders() }));
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openExtra() {
    setView("extra"); setLoading(true); setError("");
    try { setExtraCourses(await request("/api/v1/extra-courses", { headers: authHeaders() })); }
    catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openNotifications() {
    setView("notifications"); setLoading(true); setError("");
    try { setNotifications(await request("/api/v1/notifications", { headers: authHeaders() })); }
    catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openSettings() {
    setView("settings"); setLoading(true); setError("");
    try { setSettings(await request("/api/v1/settings", { headers: authHeaders() })); }
    catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function saveSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setLoading(true); setError("");
    try {
      const response = await fetch(`${API}/api/v1/settings`, {
        method: "PUT",
        headers: { ...authHeaders(), "Content-Type": "application/json" },
        body: JSON.stringify({
          preferred_language: data.get("preferred_language"),
          theme: data.get("theme"),
          notifications_enabled: data.get("notifications_enabled") === "on",
        }),
      });
      if (!response.ok) throw new Error(await response.text());
      setSettings(await response.json());
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function buy(itemId: number) {
    setLoading(true); setError("");
    try {
      await request(`/api/v1/shop/items/${itemId}/purchase`, {
        method: "POST",
        headers: { ...authHeaders(), "Content-Type": "application/json" },
        body: JSON.stringify({ quantity: 1 }),
      });
      await openShop();
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openTeacherGroup(groupId: number) {
    setLoading(true); setError("");
    try { setTeacherSubmissions(await request(`/api/v1/teacher/groups/${groupId}/submissions`, { headers: authHeaders() })); }
    catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function reviewSubmission(submissionId: number) {
    const comment = window.prompt("Izoh") || "";
    const status = window.prompt("Holat (accepted/returned)", "accepted") || "accepted";
    setLoading(true); setError("");
    try {
      await request(`/api/v1/submissions/${submissionId}/review`, {
        method: "PATCH",
        headers: { ...authHeaders(), "Content-Type": "application/json" },
        body: JSON.stringify({ status, comment }),
      });
      setTeacherSubmissions(items => items.map(item => item.id === submissionId ? { ...item, status } : item));
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openGroups() {
    setView("groups"); setLoading(true); setError("");
    try { setGroups(await request("/api/v1/groups", { headers: authHeaders() })); } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openGroup(groupId: number) {
    setLoading(true); setError("");
    try { setGroupLessons(await request(`/api/v1/groups/${groupId}/lessons`, { headers: authHeaders() })); } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function openLesson(lessonId: number, groupLessonId: number) {
    setActiveGroupLessonId(groupLessonId);
    setView("lesson"); setLoading(true); setError("");
    try {
      setLesson(await request(`/api/v1/lessons/${lessonId}`, { headers: authHeaders() }));
      setMaterials(await request(`/api/v1/lessons/${lessonId}/materials`, { headers: authHeaders() }));
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setLoading(true); setError("");
    try {
      if (!activeGroupLessonId) throw new Error("Dars tanlanmagan");
      const response = await fetch(`${API}/api/v1/group-lessons/${activeGroupLessonId}/submissions`, { method: "POST", headers: authHeaders(), body: data });
      if (!response.ok) throw new Error(await response.text());
      await response.json();
      form.reset();
    } catch (e: any) { setError(e.message); } finally { setLoading(false); }
  }

  function logout() {
    localStorage.removeItem("access_token"); localStorage.removeItem("refresh_token"); window.location.reload();
  }

  return <main className="app-shell">
    <aside><h2>O'quv markazi</h2>{roles.includes("admin") ? <button onClick={() => setView("admin")}>Admin paneli</button> : roles.includes("teacher") ? <button onClick={openTeacher}>O'qituvchi paneli</button> : <><button onClick={() => setView("dashboard")}>Bosh sahifa</button><button onClick={openGroups}>Guruhlarim</button><button onClick={openProgress}>Ko'rsatkichlar va reyting</button><button onClick={openShop}>Do'kon</button><button onClick={openPayments}>To'lovlarim</button><button onClick={openExtra}>Qo'shimcha darslar</button><button onClick={openNotifications}>Bildirishnomalar</button><button onClick={openSettings}>Sozlamalar</button></>}<button onClick={logout}>Chiqish</button></aside>
    <section className="content">
      {view === "extra" && <>
        <h1>Qo'shimcha darslar</h1><State loading={loading} error={error} empty={!loading && !extraCourses.length} />
        {extraCourses.map(course => <article className="list-card" key={course.id}><h3>{course.title}</h3><p>{course.description}</p></article>)}
      </>}
      {view === "notifications" && <>
        <h1>Bildirishnomalar</h1><State loading={loading} error={error} empty={!loading && !notifications.length} />
        {notifications.map(item => <article className="list-card" key={item.id}><h3>{item.title}</h3><p>{item.body}</p></article>)}
      </>}
      {view === "settings" && <>
        <h1>Sozlamalar</h1>
        <State loading={loading} error={error} empty={!loading && !settings} />
        {settings && <form className="submission" onSubmit={saveSettings}>
          <label>Til<select name="preferred_language" defaultValue={settings.preferred_language}><option value="uz">O'zbekcha</option><option value="ru">Русский</option><option value="en">English</option></select></label>
          <label>Mavzu<select name="theme" defaultValue={settings.theme}><option value="light">Yorug'</option><option value="dark">Tungi</option></select></label>
          <label><input name="notifications_enabled" type="checkbox" defaultChecked={settings.notifications_enabled} /> Bildirishnomalar</label>
          <button disabled={loading}>Saqlash</button>
        </form>}
      </>}
      {view === "payments" && <>
        <h1>To'lovlarim</h1><State loading={loading} error={error} empty={!loading && !payments.length && !schedules.length} />
        <h2>To'lovlar</h2>{payments.map(payment => <article className="list-card" key={payment.id}><p>{payment.invoice_no || `#${payment.id}`} — {payment.amount} so'm — {payment.status}</p></article>)}
        <h2>To'lov rejasi</h2>{schedules.map(schedule => <article className="list-card" key={schedule.id}><p>{schedule.amount} so'm — {schedule.period} — {schedule.status}</p></article>)}
      </>}
      {view === "admin" && <>
        <h1>Admin paneli</h1>
        <p>Foydalanuvchi, guruh, kurs, dars, vazifa, to'lov va do'kon CRUD API'lari mavjud.</p>
        <button onClick={openPayments}>To'lovlarni ko'rish</button>
      </>}
      {view === "progress" && <>
        <h1>Ko'rsatkichlar</h1><State loading={loading} error={error} />
        {balance && <p>XP: {balance.xp} | Kumush: {balance.silver}</p>}
        <h2>Tranzaksiyalar</h2>{transactions.map(tx => <p key={tx.id}>{tx.currency}: {tx.delta} ({tx.source_type})</p>)}
        <h2>Umumiy reyting</h2>{rankings.map(row => <p key={row.student_id}>{row.rank}. Talaba #{row.student_id} — {row.xp} XP</p>)}
      </>}
      {view === "shop" && <>
        <h1>Do'kon</h1><State loading={loading} error={error} empty={!loading && !shopItems.length} />
        {shopItems.map(item => <article className="list-card" key={item.id}>
          <h3>{item.name}</h3><p>{item.price_silver} kumush | Qoldiq: {item.stock ?? "Cheksiz"}</p>
          <button onClick={() => buy(item.id)}>Sotib olish</button>
        </article>)}
      </>}
      {view === "teacher" && <>
        <h1>O'qituvchi paneli</h1><State loading={loading} error={error} empty={!loading && !teacherGroups.length} />
        <h2>Mening guruhlarim</h2>
        {teacherGroups.map(group => <article className="list-card" key={group.id}><button onClick={() => openTeacherGroup(group.id)}>{group.name}</button></article>)}
        <h2>Vazifalar</h2>
        {teacherSubmissions.map(submission => <article className="list-card" key={submission.id}>
          <p>Talaba #{submission.student_id} — {submission.status}</p>
          <button onClick={() => reviewSubmission(submission.id)}>Tekshirish va izoh</button>
        </article>)}
        <h2>Imtihonlar</h2>
        {exams.length ? exams.map(exam => <p key={exam.id}>{exam.title} (maks. {exam.max_score})</p>) : !loading && <p>Imtihon yo'q.</p>}
      </>}
      {view === "dashboard" && <>
        <h1>Bosh sahifa</h1><State loading={loading} error={error} empty={!loading && !dashboard} />
        {dashboard && <div className="cards">
          <article><h3>Bugungi darslar</h3>{dashboard.today_lessons.length ? dashboard.today_lessons.map((x: any) => <p key={x.id}>{new Date(x.scheduled_at).toLocaleString("uz-UZ")}</p>) : <p>Bugungi dars yo'q.</p>}</article>
          <article><h3>Kalendar</h3>{dashboard.calendar.length ? dashboard.calendar.map((x: any) => <p key={x.id}>{new Date(x.scheduled_at).toLocaleDateString("uz-UZ")}</p>) : <p>Yaqin sana yo'q.</p>}</article>
          <article><h3>Yaqin muddatli vazifalar</h3>{dashboard.upcoming_tasks.length ? dashboard.upcoming_tasks.map((x: any) => <p key={x.id}>Muddat: {new Date(x.due_at).toLocaleString("uz-UZ")}</p>) : <p>Vazifa yo'q.</p>}</article>
        </div>}
      </>}
      {view === "groups" && <>
        <h1>Guruhlar va darslar</h1><State loading={loading} error={error} empty={!loading && !groups.length && !groupLessons.length} />
        {!loading && groups.map(g => <article className="list-card" key={g.id}><button onClick={() => openGroup(g.id)}>{g.name}</button></article>)}
        {groupLessons.map(gl => <article className="list-card" key={gl.id}><button onClick={() => openLesson(gl.lesson_id, gl.id)}>Dars #{gl.lesson_id} — {new Date(gl.scheduled_at).toLocaleString("uz-UZ")}</button></article>)}
      </>}
      {view === "lesson" && <>
        <button onClick={openGroups}>← Guruhlarga qaytish</button><h1>{lesson?.title || "Dars"}</h1>
        <State loading={loading} error={error} empty={!loading && !lesson} />
        {lesson && <p>{lesson.description}</p>}
        <h2>Materiallar</h2>{materials.length ? materials.map(m => <p key={m.id}>{m.title}</p>) : !loading && <p>Material yo'q.</p>}
        <h2>Vazifa topshirish</h2>
        <form className="submission" onSubmit={submit}>
          <label>Fayl (PDF/DOC/DOCX/ZIP/rasm, 10 MB gacha)<input name="file" type="file" accept=".pdf,.doc,.docx,.zip,.png,.jpg,.jpeg" /></label>
          <label>GitHub havola<input name="github_url" type="url" /></label>
          <button disabled={loading}>Topshirish</button>
        </form>
      </>}
    </section>
  </main>;
}

function App() {
  const [authenticated, setAuthenticated] = useState(Boolean(localStorage.getItem("access_token")));
  return authenticated ? <Protected /> : <Login onLogin={() => setAuthenticated(true)} />;
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);

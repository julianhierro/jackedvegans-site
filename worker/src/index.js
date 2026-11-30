// jv-site-forms — receives the jackedvegans.com website forms and puts the lead into GoHighLevel.
// Secret: GHL_API_KEY (private integration token for location UPPOPTGzWHNSjvwnwlA4).
// Each form maps to the tags/source the old WordPress-embedded GHL forms used, so the same
// tag-triggered automations fire.

const LOCATION = "UPPOPTGzWHNSjvwnwlA4";
const API = "https://services.leadconnectorhq.com";

const FORMS = {
  // home + about page: "7-day mini course" opt-in (old GHL form hspdnEXzVRWmkvDMjA0b, source "JV new web")
  "mini-course": { source: "JV new web", tags: ["7-day mini course website"] },
  // coaching page "latest updates" sign-up (old GHL form Ca5JGjLbsS2VmEloqD1f)
  "updates": { source: "JV new web", tags: ["website updates signup"] },
  // /diet-generator/ (original WP plugin app; it posts name+email urlencoded, old tags kept)
  "diet-generator": { source: "JV new web diet generator", tags: ["calculatorjackedvweb", "caloriecalculator"] },
  // contact page
  "contact": { source: "JV website contact form", tags: ["website contact form"] },
};

const ALLOWED = [/^https:\/\/(www\.)?jackedvegans\.com$/, /^https:\/\/julianhierro\.github\.io$/, /^http:\/\/localhost(:\d+)?$/];

function cors(origin) {
  const ok = origin && ALLOWED.some((r) => r.test(origin));
  return {
    "Access-Control-Allow-Origin": ok ? origin : "https://www.jackedvegans.com",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin",
  };
}

const json = (obj, status, headers) =>
  new Response(JSON.stringify(obj), { status, headers: { ...headers, "Content-Type": "application/json" } });

const clean = (v, max = 500) => (typeof v === "string" ? v.trim().slice(0, max) : "");

async function ghl(env, path, body) {
  const r = await fetch(API + path, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GHL_API_KEY}`,
      Version: "2021-07-28",
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`GHL ${path} ${r.status}: ${JSON.stringify(data).slice(0, 300)}`);
  return data;
}

export default {
  async fetch(req, env) {
    const h = cors(req.headers.get("Origin"));
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    const url = new URL(req.url);
    if (req.method === "GET" && url.pathname === "/health") return json({ ok: true, key: !!env.GHL_API_KEY }, 200, h);
    if (req.method !== "POST") return json({ error: "method" }, 405, h);

    const form = FORMS[url.pathname.replace(/^\/+|\/+$/g, "")];
    if (!form) return json({ error: "unknown form" }, 404, h);

    let d;
    try {
      const ct = req.headers.get("Content-Type") || "";
      d = ct.includes("application/json") ? await req.json() : Object.fromEntries(await req.formData());
    } catch { return json({ error: "bad body" }, 400, h); }

    if (clean(d.website)) return json({ ok: true }, 200, h); // honeypot: bots fill the hidden field

    const email = clean(d.email, 200).toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return json({ error: "Please enter a valid email." }, 422, h);
    const name = clean(d.name || d.firstName, 120);
    const [firstName, ...rest] = name.split(/\s+/);

    if (!env.GHL_API_KEY) return json({ error: "Form is not connected yet." }, 503, h);

    try {
      const contact = {
        locationId: LOCATION,
        email,
        source: form.source,
        tags: form.tags,
      };
      if (firstName) contact.firstName = firstName;
      if (rest.length && !d.firstName) contact.lastName = rest.join(" ");
      if (clean(d.phone)) contact.phone = clean(d.phone, 40);
      const up = await ghl(env, "/contacts/upsert", contact);
      const id = up?.contact?.id;
      // upsert can replace tags on an existing contact; add them explicitly so they stack instead.
      if (id) await ghl(env, `/contacts/${id}/tags`, { tags: form.tags }).catch(() => {});
      const lines = [];
      if (clean(d.age)) lines.push(`Age: ${clean(d.age, 20)}`);
      if (clean(d.message, 5000)) lines.push(`Message: ${clean(d.message, 5000)}`);
      if (clean(d.page)) lines.push(`Page: ${clean(d.page, 300)}`);
      if (id && lines.length > (d.page ? 1 : 0)) {
        await ghl(env, `/contacts/${id}/notes`, { body: `Website form (${url.pathname.slice(1)})\n` + lines.join("\n") }).catch(() => {});
      }
      return json({ ok: true }, 200, h);
    } catch (e) {
      console.log(String(e));
      return json({ error: "Something went wrong. Please try again or email julian@jackedvegans.com." }, 502, h);
    }
  },
};

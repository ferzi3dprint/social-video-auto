// Nagyi meséi – „új mese érkezett” e-mail a családtagoknak.
// A családi oldal hívja meg szinkron után: { recordings: ["<recording uuid>", ...] }
// A levelet a meglévő Google Apps Script küldi (nagyimeseihu@gmail.com), titkos kulccsal védve.
//
// Titkok (Supabase → Edge Functions → Secrets):
//   APPS_SCRIPT_URL   = a webalkalmazás /exec címe
//   NOTIFY_SECRET     = ugyanaz a hosszú véletlen szöveg, ami az Apps Script „Script properties”-ben van
//   SITE_URL          = a családi oldal címe, pl. https://nagyimesei.netlify.app/csalad/
import { createClient } from 'npm:@supabase/supabase-js@2.45.4';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};
const json = (b: unknown, status = 200) =>
  new Response(JSON.stringify(b), { status, headers: { ...cors, 'Content-Type': 'application/json' } });

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  try {
    const url = Deno.env.get('SUPABASE_URL')!;
    const asUser = createClient(url, Deno.env.get('SUPABASE_ANON_KEY')!, {
      global: { headers: { Authorization: req.headers.get('Authorization') ?? '' } },
    });
    const { data: { user } } = await asUser.auth.getUser();
    if (!user) return json({ error: 'unauthorized' }, 401);

    const admin = createClient(url, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
    const { data: me } = await admin.from('members').select('family_id,name').eq('user_id', user.id).single();
    if (!me) return json({ error: 'no family' }, 403);

    const { recordings } = await req.json();
    const ids = (Array.isArray(recordings) ? recordings : []).slice(0, 50);
    if (!ids.length) return json({ sent: 0 });

    const { data: recs } = await admin.from('recordings')
      .select('question_text,seconds').in('id', ids).eq('family_id', me.family_id);
    if (!recs?.length) return json({ sent: 0 });

    const { data: fam } = await admin.from('families').select('display_name').eq('id', me.family_id).single();
    const { data: to } = await admin.from('members').select('email')
      .eq('family_id', me.family_id).eq('notify', true).neq('user_id', user.id);
    if (!to?.length) return json({ sent: 0 });

    const r = await fetch(Deno.env.get('APPS_SCRIPT_URL')!, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify({
        kind: 'story_notify',
        secret: Deno.env.get('NOTIFY_SECRET'),
        family: fam?.display_name ?? '',
        by: me.name,
        to: to.map((x) => x.email).slice(0, 20),
        stories: recs.map((x) => ({ q: x.question_text ?? 'Mese', sec: Math.round(x.seconds ?? 0) })),
        link: Deno.env.get('SITE_URL') ?? '',
      }),
    });
    const text = await r.text();
    return json({ sent: text.trim() === 'ok' ? to.length : 0, mail: text.trim() });
  } catch (e) {
    return json({ error: String(e) }, 500);
  }
});

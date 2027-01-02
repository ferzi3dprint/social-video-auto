// Nagyi meséi – egy mese szöveges átírása (beszéd → szöveg), magyar nyelven.
// A családi oldal hívja meg: { id: "<recording uuid>" }  →  { text }
//
// Titkok (Supabase → Edge Functions → Secrets):
//   OPENAI_API_KEY    = az OpenAI API-kulcs (platform.openai.com)
//   TRANSCRIBE_MODEL  = opcionális, alapból "whisper-1"
// Költség: kb. 0,006 USD / perc (whisper-1). A WAV legfeljebb 25 MB lehet (kb. 13 perc).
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

    const { id } = await req.json();
    // the user's own client can only see its own family's recordings (row level security)
    const { data: rec } = await asUser.from('recordings').select('id,path,bytes,question_text').eq('id', id).single();
    if (!rec) return json({ error: 'A mese nem található.' }, 404);
    if ((rec.bytes ?? 0) > 25_000_000) return json({ error: 'A mese túl hosszú az átíráshoz.' }, 413);

    const admin = createClient(url, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
    const { data: blob, error } = await admin.storage.from('csalad').download(rec.path);
    if (error || !blob) return json({ error: 'A hangfájl nem tölthető le.' }, 500);

    const fd = new FormData();
    const mp3 = /\.mp3$/i.test(rec.path);   // stories are stored compressed (mp3); older ones may be wav
    fd.append('file', new File([blob], mp3 ? 'mese.mp3' : 'mese.wav', { type: mp3 ? 'audio/mpeg' : 'audio/wav' }));
    fd.append('model', Deno.env.get('TRANSCRIBE_MODEL') ?? 'whisper-1');
    fd.append('language', 'hu');
    if (rec.question_text) fd.append('prompt', `Egy nagymama válaszol erre a kérdésre: ${rec.question_text}`);
    const r = await fetch('https://api.openai.com/v1/audio/transcriptions', {
      method: 'POST',
      headers: { Authorization: `Bearer ${Deno.env.get('OPENAI_API_KEY')}` },
      body: fd,
    });
    const j = await r.json();
    if (!r.ok) return json({ error: j?.error?.message ?? 'Az átírás nem sikerült.' }, 502);

    const text = String(j.text ?? '').trim();
    await admin.from('recordings').update({ transcript: text, transcript_at: new Date().toISOString() }).eq('id', id);
    return json({ text });
  } catch (e) {
    return json({ error: String(e) }, 500);
  }
});

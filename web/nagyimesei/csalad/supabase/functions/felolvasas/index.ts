// Nagyi meséi – a beírt kérdés felolvasása barátságos AI-hangon (szöveg → hang).
// A családi oldal hívja meg kérdés mentésekor: { text, slow }  →  hangfájl (az oldal 16 kHz-es WAV-vá alakítja).
// slow = a könyv menüjében „Felolvasás: Lassú” – nyugodtabb tempó (alapból igen).
//
// A hangot TE választod ki a titkokkal (Supabase → Edge Functions → Secrets):
//   TTS_PROVIDER          = "elevenlabs" vagy "azure"
//   ElevenLabs:  ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID  (a Voice Library-ben kiválasztott hang azonosítója)
//                ELEVENLABS_MODEL (opcionális, alapból "eleven_multilingual_v2")
//   Azure:       AZURE_SPEECH_KEY, AZURE_SPEECH_REGION (pl. "westeurope"),
//                AZURE_VOICE (pl. "hu-HU-NoemiNeural" vagy "hu-HU-TamasNeural"), AZURE_RATE (pl. "-8%")
import { createClient } from 'npm:@supabase/supabase-js@2.45.4';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};
const json = (b: unknown, status = 200) =>
  new Response(JSON.stringify(b), { status, headers: { ...cors, 'Content-Type': 'application/json' } });
const xml = (s: string) => s.replace(/[<>&'"]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' }[c]!));

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  try {
    // a nyilvános kulcs: amit az oldal küld (apikey fejléc), különben a régi anon kulcs
    const pubKey = req.headers.get('apikey') || Deno.env.get('SUPABASE_ANON_KEY') || '';
    const asUser = createClient(Deno.env.get('SUPABASE_URL')!, pubKey, {
      global: { headers: { Authorization: req.headers.get('Authorization') ?? '' } },
    });
    const { data: { user } } = await asUser.auth.getUser();
    if (!user) return json({ error: 'unauthorized' }, 401);

    const { text, slow } = await req.json();
    const isSlow = slow !== false;
    const t = String(text ?? '').trim().slice(0, 300);
    if (!t) return json({ error: 'Üres kérdés.' }, 400);

    const provider = (Deno.env.get('TTS_PROVIDER') ?? 'elevenlabs').toLowerCase();
    let r: Response;
    if (provider === 'azure') {
      const voice = Deno.env.get('AZURE_VOICE') ?? 'hu-HU-NoemiNeural';
      const rate = isSlow ? (Deno.env.get('AZURE_RATE') ?? '-12%') : '0%';
      r = await fetch(`https://${Deno.env.get('AZURE_SPEECH_REGION')}.tts.speech.microsoft.com/cognitiveservices/v1`, {
        method: 'POST',
        headers: {
          'Ocp-Apim-Subscription-Key': Deno.env.get('AZURE_SPEECH_KEY')!,
          'Content-Type': 'application/ssml+xml',
          'X-Microsoft-OutputFormat': 'riff-16khz-16bit-mono-pcm',
          'User-Agent': 'nagyi-mesei',
        },
        body: `<speak version="1.0" xml:lang="hu-HU"><voice name="${xml(voice)}"><prosody rate="${xml(rate)}">${xml(t)}</prosody></voice></speak>`,
      });
    } else {
      r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${Deno.env.get('ELEVENLABS_VOICE_ID')}?output_format=mp3_44100_128`, {
        method: 'POST',
        headers: { 'xi-api-key': Deno.env.get('ELEVENLABS_API_KEY')!, 'Content-Type': 'application/json', Accept: 'audio/mpeg' },
        body: JSON.stringify({
          text: t,
          model_id: Deno.env.get('ELEVENLABS_MODEL') ?? 'eleven_multilingual_v2',
          voice_settings: { stability: 0.55, similarity_boost: 0.75, style: 0.15, use_speaker_boost: true, speed: isSlow ? 0.88 : 1.0 },
        }),
      });
    }
    if (!r.ok) return json({ error: `A felolvasás nem sikerült (${r.status}): ${(await r.text()).slice(0, 200)}` }, 502);
    // application/octet-stream → the Supabase client hands it to the page as a Blob
    return new Response(await r.arrayBuffer(), { headers: { ...cors, 'Content-Type': 'application/octet-stream' } });
  } catch (e) {
    return json({ error: String(e) }, 500);
  }
});

# Előre ütemezett posztok (Ferzi, HU+EN)
`sched/<ÉÉÉÉ-HH-NN>/<név>.mp4` + `<név>.json` (a post-file json-ja, plusz `_profile`, `_platforms`, `_series`, `_at` "HH:MM").
A `scheduled-posts` workflow minden nap 18:31-kor (UTC, = 19:31 → télen; lásd a cron-t) indul, megvárja az `_at` időt
(budapesti idő), kiposztolja az aznapi mappát, és törli. Így a posztolás nem függ a Claude-chat keretétől.

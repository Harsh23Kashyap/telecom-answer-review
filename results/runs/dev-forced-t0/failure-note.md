# Failed attempt, kept

The Ollama server started at 01:39:50 and answered the first call with HTTP 500 after 18.6 s (curl exit 52, empty reply), then stopped accepting connections (curl exit 7 on the other 39 calls). The server log (`private/runs/dev-forced-t0/server.log`) shows no error line. The runner at that time recorded transport failures as unparsed decisions, so all 40 rows here are `unparsed`. The runner now stops at the first transport failure and writes `failed.json`. Repeated as `dev-forced-t0-r2`. This attempt is not used in any analysis.

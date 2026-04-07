## Railway deploy (minimal setup)

1. Push this project to GitHub repo: `zavet2-coder/salon_shablon`.
2. In Railway: `New Project -> Deploy from GitHub Repo`.
3. Select this repo.
4. Add Variables from `.env.example`:
   - `BOT_TOKEN`
   - `ADMIN_ID`
   - `ADMIN_BOT_TOKEN`
   - `ADMIN_BOT_OWNER_ID`
   - `WEBAPP_URL` (set to your Railway public URL + `/client-webapp.html`)
   - `CHANNEL_ID`
   - `CHANNEL_LINK`
   - `PAYMENT_PHONE`
5. Deploy.

### Notes
- `railway.json` and `Procfile` are already included.
- Start command is `python run_all_railway.py` (runs webapp server + main bot + admin bot).
- SQLite DB is local to Railway service instance. For production-grade persistence use external DB.

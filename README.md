# Evac-Assist-
Evacuation software 

## LinkedIn Flyer Agent

Automated agent for posting the **GridHack 2026** flyer to LinkedIn climate, energy, and AI groups.

### Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Create a LinkedIn App** at https://www.linkedin.com/developers/apps
   - Add the redirect URL: `http://localhost:8080/callback`
   - Request the scopes: `openid`, `profile`, `w_member_social`

3. **Configure credentials:**
   ```bash
   cp .env.example .env
   # Edit .env with your LinkedIn app credentials
   ```

4. **Add your flyer image** to `assets/gridhack2026_flyer.png`

5. **Add LinkedIn group IDs** in `linkedin_flyer_agent/config.py` under `TARGET_GROUPS`. Find group IDs from the group URL on LinkedIn (e.g., `linkedin.com/groups/12345` -> ID is `12345`).

### Usage

```bash
# Authenticate with LinkedIn (opens browser)
python -m linkedin_flyer_agent auth

# Preview the post content and target groups
python -m linkedin_flyer_agent preview

# Post to all groups (dry run)
python -m linkedin_flyer_agent post --dry-run

# Post to all groups for real
python -m linkedin_flyer_agent post

# Post only to climate groups
python -m linkedin_flyer_agent post --categories climate

# Post to groups but skip personal feed
python -m linkedin_flyer_agent post --no-feed
```

### Target Group Categories

- **Climate**: Climate Change & Sustainability, Climate Action Network, etc.
- **Energy**: Energy Efficiency, Clean Energy, Building Energy, etc.
- **AI**: AI for Good, Responsible AI, Machine Learning, etc.

### Architecture

```
linkedin_flyer_agent/
  config.py       - Configuration, flyer text, target group definitions
  linkedin_api.py - LinkedIn API client (OAuth, image upload, posting)
  agent.py        - Main agent logic with reporting
  auth_server.py  - Local OAuth callback server
  cli.py          - Command-line interface
```

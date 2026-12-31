# Instagram page agent

- **Every Sunday, about 17:17 (Kigali):** reads how past posts did, then writes, checks and draws the next 21 posts and checks the Instagram token.
- **Three times a day, about 07:07, 12:07 and 19:07 (Kigali):** publishes one post: slides, or a reel about once a day. If Instagram refuses a reel, the slides go out instead. GitHub can start scheduled jobs late or skip them, so each slot has spare start times, and a scheduled task in Claude also starts each slot (`timer` = true). Two timers never cause a double post. If a run is so late that two posts would land within 2.5 hours, one is skipped.

## Safety without manual review

1. Fixed code rules block risky wording, links and unsourced statistics.
2. A second, separate AI review rejects anything unsafe. Rejected posts are rewritten, up to 3 attempts in total. It also rejects generic or AI-sounding writing.
3. If a post still fails, a pre-written post from `bank/` is used. If none is left, nothing is published.
4. The agent has no access to DMs or comments. You answer those.

## Look

One look: flat colour, one typeface, the page name at the foot. There are three kinds of post: the letter from Summer (`summer`), a short thought in slides (`plain`) and a video where the words appear line by line (`reel`). No photos are used, so no AI label is needed. The colours are in `PAIRS` in `agent/render.py`.

## Setup

Never paste a token or key into a file or a chat. They go only in GitHub Secrets.

### 1. Instagram
Switch the page to a professional account (Creator or Business) and make it public.

### 2. Meta app (Unified login)
1. At developers.facebook.com, open the app, then **Use cases > Instagram > Customize > API setup with Unified login**.
2. Connect a business portfolio, and add the Instagram account to it in Meta Business Suite.
3. Create the login configuration from the template. Keep `instagram_basic`, `instagram_content_publish` and `instagram_manage_insights`. Token expiry: never.
4. Add the account as an **Instagram Tester** and accept the invite on instagram.com.
5. Click **Generate token** and copy it straight into GitHub Secrets.

App Review should not be needed for an app that serves only your own account. Older Instagram login tokens (60 days) also work, but then `GH_PAT` is needed so the agent can renew them.

### 3. Claude API key
At platform.claude.com, add a small credit, set a monthly spend limit and create an API key.

### 4. GitHub
1. Create a **public** repository. Instagram must be able to load the images. Anyone can also see upcoming posts there.
2. Only for older Instagram login tokens: create a fine-grained token (**Settings > Developer settings**) for this repository only, with **Secrets: Read and write**. Note its expiry date.
3. In the repository, open **Settings > Secrets and variables > Actions** and add these **Secrets**:

| Secret | Value |
|---|---|
| `IG_TOKEN` | Instagram token from step 2 |
| `ANTHROPIC_API_KEY` | Claude key from step 3 |
| `GH_PAT` (only for older Instagram login tokens) | GitHub token from step 4.2 |

4. Under **Variables**, add `PAUSED` = `true` for now. Optional: `PAGE_LANGUAGE` (`English` or `French`; the backup posts in `bank/` are in English).
5. Upload everything in this folder, including the hidden `.github` folder.

### 5. Test and start
1. Set `PAUSED` to `false`.
2. **Actions > 1 - Write the week > Run workflow.** Run this before the first publish: it draws the backup posts. Look at the images in `posts/` and `bank/`.
3. **Actions > 2 - Publish today > Run workflow**, with **Test only** ticked. Nothing is published.
4. Run it again with **Test only** unticked. Your first post goes live.

## Learning

After 10 posts with at least 50 reach, looks that people send and save come up more often, and the writer sees which ideas worked. It is told never to become more graphic to get reach.

## Free mode

Without `ANTHROPIC_API_KEY`, the agent publishes the prepared posts in `bank/`, three a day, in the order of `bank/order.json`, and writes nothing new. No post repeats within 60 days. Add the key at any time to switch on new posts.

## Later

- **Stop everything:** set `PAUSED` to `true`. Manual runs of the weekly job and test-only runs still work while paused.
- **Remove an upcoming post:** delete its folder in `posts/`.
- **Change topics or voice:** edit `agent/guide.md`.
- **Something failed:** GitHub emails you, if Actions notifications are on.
- **Music:** reels use a track from Meta's catalogue when Meta allows it for the account. Otherwise they keep the sound made by the program.

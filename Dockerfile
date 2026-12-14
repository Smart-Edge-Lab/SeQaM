# Image that runs Claude Code with the Chrome browser tool.
FROM node:22-bookworm-slim

# --- System deps + Google Chrome (needed for `claude --chrome`) --------------
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl gnupg git \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://dl.google.com/linux/linux_signing_key.pub \
        | gpg --dearmor -o /etc/apt/keyrings/google-chrome.gpg \
    && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/google-chrome.gpg] \
        http://dl.google.com/linux/chrome/deb/ stable main" \
        > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update && apt-get install -y --no-install-recommends \
        google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# --- Claude Code CLI ---------------------------------------------------------
RUN npm install -g @anthropic-ai/claude-code

# --- GitLab CLI (glab) -------------------------------------------------------
# Installed system-wide (PREFIX=/usr/local) so it is on PATH for the non-root
# `node` user too. The agent uses it to talk to the university GitLab.
COPY scripts/install-glab.sh /usr/local/bin/install-glab.sh
RUN chmod +x /usr/local/bin/install-glab.sh \
    && PREFIX=/usr/local /usr/local/bin/install-glab.sh

COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# `--dangerously-skip-permissions` refuses to run as root, so drop to the
# non-root `node` user (uid 1000) that ships with the base image. uid 1000 also
# matches the typical host user, so writes to the mounted /workspace keep sane
# ownership.
# Create /workspace explicitly and hand it to `node`: a bare WORKDIR would make
# it root-owned, and the entrypoint's clone into it would then fail.
RUN mkdir -p /workspace /home/node/.claude && chown -R node:node /workspace /home/node/.claude
WORKDIR /workspace
USER node

ENTRYPOINT ["docker-entrypoint.sh"]
# Overridden by docker-compose, kept here so the image is runnable standalone.
CMD ["claude", "--dangerously-skip-permissions", "--chrome", "-p", "start team-lead agent"]

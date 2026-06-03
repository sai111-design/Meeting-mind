# ---------- builder ----------
# node:20-slim (Debian/glibc) avoids the musl-specific rollup native binary
# path. Combined with `npm install` below, this side-steps npm/cli#4828.
FROM node:20-slim AS builder

WORKDIR /app

COPY package*.json ./

# Workaround for npm bug #4828: `npm ci` will not install optional native
# binaries that the lockfile doesn't already pin for the current platform,
# so a Windows-generated lockfile makes Vite/Rollup fail on a Linux build
# host. Removing the lockfile and running `npm install --include=optional`
# lets npm resolve the platform-specific Rollup binary at build time.
RUN rm -f package-lock.json \
    && npm install --include=optional --no-audit --no-fund

COPY . .
RUN npm run build


# ---------- runtime ----------
# nginx:alpine is ~22 MB and serves the static Vite build under the standard
# SPA-friendly config (HTML5 history fallback, gzipped assets).
FROM nginx:alpine AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]

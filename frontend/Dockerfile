# Mihenk paneli (Next.js). Derleme bağlamı: frontend/
#   docker build --build-arg MIHENK_API_URL=http://api:8000 -t mihenk-panel frontend
FROM node:24-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

FROM node:24-alpine AS build
WORKDIR /app
# rewrites derleme anında üretilir: API adresi burada verilmeli.
ARG MIHENK_API_URL=http://api:8000
ENV MIHENK_API_URL=$MIHENK_API_URL NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:24-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]

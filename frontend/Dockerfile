# Build stage
FROM node:18-alpine AS builder
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install --no-audit --no-fund

# Copy source
COPY . .

# Build
RUN npm run build

# Runtime stage
FROM node:18-alpine
WORKDIR /app

# Copy built files
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package*.json ./

# Install production dependencies only
RUN npm install --omit=dev --no-audit --no-fund

EXPOSE 3000

ENV NODE_ENV=production

CMD ["npm", "start"]

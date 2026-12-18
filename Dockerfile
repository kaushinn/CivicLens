FROM node:24-alpine AS ui
WORKDIR /ui
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY src ./src
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py assessment.py worker.py phone_app.py .
COPY backend ./backend
COPY tests ./tests
COPY seed.py .
COPY static/index.html static/style.css static/citizen-worker.js ./static/
COPY --from=ui /ui/static/app.js ./static/app.js
COPY --from=ui /ui/node_modules/leaflet/dist ./static/leaflet
USER 65534
EXPOSE 8080
CMD ["gunicorn","--workers","2","--threads","4","--timeout","65","--bind","0.0.0.0:8080","server:app"]

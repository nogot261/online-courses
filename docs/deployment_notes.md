# Заметки для загрузки на GitHub и Render

## GitHub

```bash
git init
git add .
git commit -m "Initial online courses information system"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

## Render

Вариант 1: Blueprint по файлу `render.yaml`.

Вариант 2: обычный Web Service с Dockerfile из корня проекта.

После деплоя проверить:

```text
https://<your-render-app>.onrender.com/health
```

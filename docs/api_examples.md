# Примеры API-запросов

Публичные методы:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/courses
curl http://localhost:8000/api/courses/1
```

Методы создания и изменения данных требуют входа через веб-сессию. Для расширения проекта можно добавить JWT-токены и использовать их в заголовке `Authorization`.

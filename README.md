# 12 столов — Онлайн настольная игра

Vue 3 + Vite фронтенд + Flask + Socket.IO бэкенд для онлайн-настольных игр.

## Стек

**Фронтенд:** Vue 3, Vite, Pinia, Vue Router, TailwindCSS, socket.io-client
**Бэкенд:** Python, Flask, Flask-SocketIO, Flask-JWT-Extended, SQLAlchemy

## Быстрый старт

### 1. Фронтенд

```bash
npm install
npm run dev
```

Откройте http://localhost:5173

### 2. Бэкенд

**Windows:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
python app.py
```

Бэкенд запустится на http://localhost:5000

## Функционал

### Авторизация
- Регистрация и вход через `/auth`
- JWT токены сохраняются в localStorage
- Автоматическое подключение WebSocket при входе

### Игровое поле
- **Рисование** — плавные линии (quadraticCurveTo)
- **Карты** — добавление, редактирование, переворот (face up/down)
- **Стопки карт** — кнопка "Layers" на карте → клик на другую карту
- **Панорамирование** — Alt + drag или средняя кнопка мыши
- **Зум** — Ctrl + колесо мыши или кнопки +/-
- **Выделение** — Ctrl+Click (множественное), Shift+Click (диапазон), Ctrl+A (все)

### Онлайн (WebSocket)
Все действия синхронизируются между игроками в реальном времени:
- Перемещение объектов
- Переворот/поворот карт
- Создание/удаление объектов
- Рисование
- Чат

## API Endpoints

### Авторизация
| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/api/auth/register` | Регистрация |
| POST | `/api/auth/login` | Вход |
| GET | `/api/auth/me` | Текущий пользователь |

### Игровые сессии
| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/api/game/sessions` | Создать сессию |
| GET | `/api/game/sessions` | Список сессий |
| POST | `/api/game/sessions/:id/join` | Войти в сессию |
| PUT | `/api/game/sessions/:id/state` | Сохранить состояние |

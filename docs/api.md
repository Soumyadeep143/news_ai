# API Documentation

## Base URL
`http://localhost:8000/api`

## Endpoints

### News
- `GET /news` - Get news feed (sortable, filterable)
- `GET /news/{id}` - Get single news item

### Favorites
- `GET /favorites` - List user favorites
- `POST /favorites/{news_id}` - Add to favorites
- `DELETE /favorites/{news_id}` - Remove from favorites

### Broadcasting
- `POST /broadcast/email` - Send via email
- `POST /broadcast/linkedin` - Share to LinkedIn
- `POST /broadcast/whatsapp` - Send via WhatsApp
- `POST /broadcast/newsletter` - Add to newsletter
- `POST /broadcast/blog` - Publish as blog
- `GET /broadcast/status/{id}` - Check broadcast status

### Sources (Admin)
- `GET /sources` - List all sources
- `POST /sources` - Create source
- `PUT /sources/{id}` - Update source
- `DELETE /sources/{id}` - Delete source
- `POST /sources/{id}/toggle` - Toggle source status

### Auth
- `POST /auth/login` - User login
- `POST /auth/signup` - User registration
- `POST /auth/logout` - Logout
- `GET /auth/profile` - Get user profile

### Admin
- `POST /refresh` - Re-fetch and re-dedup all news

## Authentication
JWT Bearer token in `Authorization` header

## Response Format
```json
{
  "items": [],
  "total": 0,
  "limit": 50,
  "offset": 0
}
```

# Delivery Services Management System API

A full-featured Django REST API for managing parcel deliveries, riders, payments, and logistics.

---

## Tech Stack
- **Django 4.2** + **Django REST Framework**
- **PostgreSQL** (configurable)
- **JWT Auth** via `djangorestframework-simplejwt`
- **Paystack** payment gateway
- **Swagger/ReDoc** API documentation

---

## Quick Start

### 1. Clone & Install
```bash
git clone <your-repo>
cd delivery_system
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your PostgreSQL and Paystack credentials
```

### 3. Create the Database (PostgreSQL)
```sql
-- In psql:
CREATE DATABASE delivery_db;
```
Then run the migrations:
```bash
python manage.py migrate
python manage.py createsuperuser
```

Or apply the raw schema from `db_schema.sql` (run **after** `migrate` for reference only):
```bash
psql -U postgres -d delivery_db -f db_schema.sql
```

### 4. Run the Server
```bash
python manage.py runserver
```

### 5. API Docs
- Swagger UI: http://localhost:8000/api/docs/
- ReDoc:       http://localhost:8000/api/redoc/

---

## User Roles
| Role | Capabilities |
|------|-------------|
| **Customer** | Create deliveries, pay, track, rate riders |
| **Rider** | Accept & manage deliveries, update location, withdraw earnings |
| **Admin** | Approve riders, monitor everything, view analytics |

---

## API Endpoints

### Authentication — `/api/auth/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/register/` | None | Register customer or rider applicant |
| POST | `/login/` | None | Login — returns JWT tokens |
| POST | `/logout/` | Bearer | Blacklist refresh token |
| POST | `/refresh/` | None | Refresh access token |
| GET/PATCH | `/profile/` | Bearer | View or update own profile |
| POST | `/reset-password/` | None | Request password reset |
| POST | `/reset-password/confirm/` | None | Confirm password reset |

### Riders — `/api/riders/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/register/` | Customer | Apply to become a rider |
| GET/PATCH | `/profile/` | Rider | Get or update rider profile |
| PATCH | `/location/` | Rider | Update current GPS location |

### Admin — `/api/admin/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/riders/` | Admin | List all riders (filter by `?status=pending`) |
| GET | `/riders/pending/` | Admin | List pending applications |
| PATCH | `/riders/{id}/approve/` | Admin | Approve a rider |
| PATCH | `/riders/{id}/reject/` | Admin | Reject a rider |

### Deliveries — `/api/deliveries/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/` | Bearer | List deliveries (scoped to role) |
| POST | `/` | Customer | Create a delivery request |
| GET | `/available/` | Rider | See pending deliveries to accept |
| GET | `/{id}/` | Bearer | Get delivery detail |
| PUT/PATCH | `/{id}/` | Bearer | Update delivery |
| DELETE | `/{id}/` | Customer | Delete pending delivery |
| PATCH | `/{id}/status/` | Bearer | Advance delivery through the workflow |
| GET | `/{id}/tracking/` | Bearer | Full tracking timeline + rider location |
| PATCH | `/{id}/location/` | Rider | Push live location update |
| PATCH | `/{id}/proof/` | Rider | Upload proof-of-delivery image |

### Payments — `/api/payments/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/` | Bearer | List payments |
| POST | `/initiate/` | Customer | Initiate Paystack / cash / wallet payment |
| POST | `/verify/` | Customer | Verify Paystack payment after redirect |
| GET | `/{id}/` | Bearer | Get payment detail |

### Wallet — `/api/wallet/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/` | Bearer | Wallet balance + recent transactions |
| POST | `/withdraw/` | Rider | Request a withdrawal |
| GET | `/transactions/` | Bearer | Full transaction history |

### Addresses — `/api/addresses/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET/POST | `/` | Bearer | List or create saved addresses |
| GET/PUT/DELETE | `/{id}/` | Bearer | Get, update or delete an address |

### Reviews — `/api/reviews/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET/POST | `/` | Bearer | List or submit a review (after delivery) |

### Notifications — `/api/notifications/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/` | Bearer | List notifications (`?unread=1` to filter) |
| POST | `/mark-all-read/` | Bearer | Mark all as read |
| GET/DELETE | `/{id}/` | Bearer | Read or delete single notification |

### Analytics — `/api/analytics/`
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/admin/` | Admin | Platform-wide dashboard |
| GET | `/rider/` | Rider | Personal performance stats |

---

## Delivery Status Workflow
```
pending → accepted → picked_up → in_transit → delivered
   ↓          ↓
cancelled  cancelled
```

---

## Paystack Payment Flow
1. `POST /api/payments/initiate/` with `delivery_id` and `method: "paystack"`
2. Redirect user to `authorization_url` returned in response
3. After payment, Paystack redirects to your `callback_url`
4. Call `POST /api/payments/verify/` with the `reference` to confirm

**Replace** `PAYSTACK_SECRET_KEY` in your `.env` with your real key.

---

## Fee Calculation
- Base fee: **₦500**
- Per km: **₦150**
- Weight surcharge: **₦50/kg**
- Rider receives **80%** of the delivery fee

---

## Running Tests
```bash
python manage.py test tests
```

---

## Database Setup (SQL)

See `db_schema.sql` for the raw PostgreSQL schema. For normal use, run:
```bash
python manage.py migrate
```

---

## Project Structure
```
delivery_system/      # Django project settings & URLs
authentication/       # Custom user model, JWT auth, registration
riders/               # Rider profiles, admin approval
deliveries/           # Delivery requests, tracking, status workflow
payments/             # Paystack integration, cash, wallet payments
wallet/               # Earnings, balance, withdrawals
addresses/            # Saved addresses
reviews/              # Ratings and feedback
notifications/        # In-app notifications
analytics/            # Admin & rider dashboards
tests/                # API & permission test suite
```

# 💰 Budget Buddy+ — AI Personal Finance Guardian

A complete, production-ready mobile app that syncs with bank accounts, analyzes spending, predicts bills, and gives personalized financial advice — all powered by AI.

## 🎯 Features

### Core Features
- 🏦 **Bank Account Linking** - Connect unlimited accounts via Plaid
- 📊 **Automatic Categorization** - AI-powered expense categorization
- 💡 **Smart Insights** - Personalized financial advice and warnings
- 📈 **Cash Flow Predictions** - Forecast future balances
- 🔔 **Smart Alerts** - Overspending, bill reminders, subscription tracking
- 🎯 **Savings Goals** - Set and track financial goals
- 📱 **Beautiful UI** - Modern, intuitive design

### Premium Features
- Unlimited bank accounts
- Advanced AI insights
- Cash flow predictions
- Subscription tracking
- Real-time alerts
- Export to PDF
- Custom categories

### Pricing
- **Free**: 1 account, basic insights, 20 transactions/month
- **Premium Monthly**: $4.99/month
- **Premium Yearly**: $29/year (save 50%)
- **7-day free trial** for all new users

## 🏗️ Tech Stack

### Frontend (Mobile App)
- **React Native** + **Expo** - Cross-platform mobile framework
- **TypeScript** - Type safety
- **Expo Router** - File-based navigation
- **Zustand** - State management
- **React Query** - Server state & caching
- **Victory Native** - Charts and visualizations
- **Plaid Link SDK** - Bank account linking

### Backend (API)
- **FastAPI** - Modern Python web framework
- **PostgreSQL** - Primary database
- **SQLAlchemy** - ORM
- **Plaid API** - Bank transaction data
- **Stripe** - Subscription payments
- **scikit-learn** - ML for predictions

### AI Engine
- Transaction categorization (rule-based + ML)
- Expense prediction (linear regression)
- Recurring transaction detection
- Personalized insight generation

## 📦 Installation & Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- Plaid account (sandbox mode for development)
- Stripe account

### Backend Setup

1. **Install dependencies**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your credentials
```

3. **Initialize database**
```bash
# Make sure PostgreSQL is running
python -c "from database import init_db; init_db()"
```

4. **Run migrations (if using Alembic)**
```bash
alembic upgrade head
```

5. **Start the server**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at: `http://localhost:8000`
API docs: `http://localhost:8000/docs`

### Frontend Setup

1. **Install dependencies**
```bash
cd frontend
npm install
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your API URL
```

3. **Start Expo**
```bash
npm start
```

4. **Run on device/simulator**
- Press `i` for iOS simulator
- Press `a` for Android emulator
- Scan QR code with Expo Go app for physical device

## 🧪 Running Tests

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 🚀 Deployment

### Backend Deployment (Railway/Render/AWS)

1. **Prepare for production**
- Set `DEBUG=False` in .env
- Configure production database URL
- Set secure `SECRET_KEY`

2. **Deploy to Railway (recommended)**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Create project
railway init

# Add PostgreSQL
railway add

# Deploy
railway up
```

3. **Set environment variables** in Railway dashboard

### Frontend Deployment (Expo)

1. **Configure EAS**
```bash
npm install -g eas-cli
eas login
eas build:configure
```

2. **Build for iOS**
```bash
eas build --platform ios
```

3. **Build for Android**
```bash
eas build --platform android
```

4. **Submit to app stores**
```bash
eas submit --platform ios
eas submit --platform android
```

## 📱 App Structure

```
frontend/
├── app/
│   ├── (auth)/          # Authentication screens
│   │   ├── welcome.tsx
│   │   ├── login.tsx
│   │   └── register.tsx
│   ├── (tabs)/          # Main app tabs
│   │   ├── home.tsx
│   │   ├── transactions.tsx
│   │   ├── insights.tsx
│   │   └── settings.tsx
│   └── _layout.tsx
├── components/          # Reusable components
├── state/              # Zustand stores
├── utils/              # Utilities & API client
└── assets/             # Images, icons

backend/
├── routers/            # API endpoints
│   ├── auth_router.py
│   ├── plaid_router.py
│   ├── transactions_router.py
│   ├── insights_router.py
│   └── subscription_router.py
├── models.py           # Database models
├── ai_engine.py        # AI analysis logic
├── plaid_service.py    # Plaid integration
├── auth.py             # Authentication
├── database.py         # Database configuration
└── main.py             # FastAPI app
```

## 🔐 Security

- JWT-based authentication
- Secure token storage (expo-secure-store)
- HTTPS-only API communication
- Encrypted Plaid access tokens
- PCI-compliant Stripe integration
- Rate limiting on sensitive endpoints
- Input validation with Pydantic

## 🔑 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `GET /api/v1/auth/me` - Get current user

### Plaid Integration
- `POST /api/v1/plaid/create-link-token` - Create Plaid link token
- `POST /api/v1/plaid/exchange-token` - Exchange public token
- `GET /api/v1/plaid/accounts` - Get linked accounts
- `POST /api/v1/plaid/sync-transactions/{account_id}` - Sync transactions

### Transactions
- `GET /api/v1/transactions` - Get transactions (with filters)
- `GET /api/v1/transactions/summary` - Monthly summary
- `GET /api/v1/transactions/{id}` - Get single transaction
- `PATCH /api/v1/transactions/{id}` - Update transaction

### Insights
- `GET /api/v1/insights` - Get AI insights
- `POST /api/v1/insights/predict` - Predict cash flow (Premium)
- `GET /api/v1/insights/savings-tips` - Get savings tips (Premium)
- `GET /api/v1/insights/recurring-transactions` - Recurring txns (Premium)

### Subscription
- `POST /api/v1/subscription/create-checkout-session` - Create Stripe checkout
- `GET /api/v1/subscription/status` - Get subscription status
- `POST /api/v1/subscription/cancel` - Cancel subscription
- `POST /api/v1/subscription/webhook` - Stripe webhook handler

## 📊 Database Schema

### Users
- Authentication & profile
- Subscription tier & status
- Push notification tokens

### Accounts
- Bank account details
- Plaid integration data
- Balance information

### Transactions
- Transaction details
- AI categorization
- User notes

### AI Insights
- Generated insights
- Priority & type
- Read/dismissed status

### Alerts
- User alerts
- Notification status

## 🤖 AI Features

### Transaction Categorization
- Rule-based keyword matching
- Merchant name analysis
- Plaid category mapping
- 12 categories supported

### Recurring Transaction Detection
- Pattern recognition
- Frequency analysis (weekly/monthly/yearly)
- Confidence scoring
- Next payment prediction

### Cash Flow Prediction
- Linear regression model
- Seasonal trend analysis
- 6-month historical data
- Confidence intervals

### Insight Generation
- Overspending alerts
- Savings opportunities
- Budget warnings
- Subscription tracking
- Category comparison

## 🛠️ Development

### Code Quality
```bash
# Backend linting
flake8 backend/
black backend/

# Frontend linting
npm run lint
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1
```

## 📄 License

MIT License - see LICENSE file for details

## 👥 Support

- **Documentation**: See `/docs` folder
- **Issues**: Open GitHub issues
- **Email**: support@budgetbuddy.com

## 🎉 Acknowledgments

- Plaid for banking integration
- Stripe for payment processing
- Expo team for mobile framework
- FastAPI for amazing Python web framework

---

Built with ❤️ for better financial health

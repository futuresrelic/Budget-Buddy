# 🚀 Deployment Guide - Budget Buddy+

Complete guide for deploying Budget Buddy+ to production.

## 📋 Pre-Deployment Checklist

- [ ] Plaid production credentials obtained
- [ ] Stripe production keys configured
- [ ] PostgreSQL database provisioned
- [ ] Domain name registered (optional)
- [ ] SSL certificates configured
- [ ] Environment variables documented
- [ ] Backup strategy in place

## 🖥️ Backend Deployment

### Option 1: Railway (Recommended)

**Why Railway?**
- Easy PostgreSQL integration
- Automatic HTTPS
- Simple deployment
- Built-in monitoring

**Steps:**

1. **Install Railway CLI**
```bash
npm install -g @railway/cli
```

2. **Login to Railway**
```bash
railway login
```

3. **Create new project**
```bash
cd backend
railway init
```

4. **Add PostgreSQL database**
```bash
railway add --database postgresql
```

5. **Set environment variables**
```bash
railway variables set SECRET_KEY="your-secret-key"
railway variables set PLAID_CLIENT_ID="your-plaid-id"
railway variables set PLAID_SECRET="your-plaid-secret"
railway variables set PLAID_ENV="production"
railway variables set STRIPE_SECRET_KEY="your-stripe-key"
railway variables set STRIPE_WEBHOOK_SECRET="your-webhook-secret"
```

6. **Deploy**
```bash
railway up
```

7. **Get deployment URL**
```bash
railway open
```

### Option 2: Render

1. **Create new Web Service** on Render dashboard

2. **Configure:**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

3. **Add PostgreSQL database**
   - Create new PostgreSQL instance
   - Copy internal connection string

4. **Set environment variables** in Render dashboard

### Option 3: AWS Lightsail

1. **Create instance**
```bash
aws lightsail create-instances \
  --instance-names budget-buddy-api \
  --availability-zone us-east-1a \
  --blueprint-id ubuntu_20_04 \
  --bundle-id nano_2_0
```

2. **SSH into instance**
```bash
ssh ubuntu@<instance-ip>
```

3. **Install dependencies**
```bash
sudo apt update
sudo apt install python3-pip postgresql nginx
```

4. **Clone repository**
```bash
git clone <your-repo>
cd Budget-Buddy/backend
pip3 install -r requirements.txt
```

5. **Configure Nginx**
```nginx
server {
    listen 80;
    server_name api.budgetbuddy.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

6. **Setup systemd service**
```ini
[Unit]
Description=Budget Buddy API
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/Budget-Buddy/backend
ExecStart=/usr/local/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

7. **Start service**
```bash
sudo systemctl enable budget-buddy
sudo systemctl start budget-buddy
```

## 📱 Frontend Deployment

### Build for iOS

1. **Configure EAS**
```bash
cd frontend
npm install -g eas-cli
eas login
eas build:configure
```

2. **Update app.json**
```json
{
  "expo": {
    "ios": {
      "bundleIdentifier": "com.yourcompany.budgetbuddy",
      "buildNumber": "1.0.0"
    }
  }
}
```

3. **Build**
```bash
eas build --platform ios --profile production
```

4. **Submit to App Store**
```bash
eas submit --platform ios
```

### Build for Android

1. **Configure**
```json
{
  "expo": {
    "android": {
      "package": "com.yourcompany.budgetbuddy",
      "versionCode": 1
    }
  }
}
```

2. **Build**
```bash
eas build --platform android --profile production
```

3. **Submit to Play Store**
```bash
eas submit --platform android
```

## 🔧 Environment Variables

### Backend (.env)

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname

# Security
SECRET_KEY=<generate-with-openssl-rand-hex-32>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Plaid
PLAID_CLIENT_ID=<your-plaid-client-id>
PLAID_SECRET=<your-plaid-secret>
PLAID_ENV=production
PLAID_REDIRECT_URI=https://api.budgetbuddy.com/api/plaid/callback

# Stripe
STRIPE_SECRET_KEY=sk_live_<your-key>
STRIPE_PUBLISHABLE_KEY=pk_live_<your-key>
STRIPE_WEBHOOK_SECRET=whsec_<your-secret>
STRIPE_MONTHLY_PRICE_ID=price_<your-price-id>
STRIPE_YEARLY_PRICE_ID=price_<your-price-id>

# App
ENVIRONMENT=production
DEBUG=False
ALLOWED_ORIGINS=https://app.budgetbuddy.com
```

### Frontend (.env)

```bash
API_URL=https://api.budgetbuddy.com/api/v1
STRIPE_PUBLISHABLE_KEY=pk_live_<your-key>
```

## 🔐 Security Hardening

1. **Enable HTTPS**
   - Use Let's Encrypt for SSL
   - Enforce HTTPS redirects

2. **Database Security**
   - Use strong passwords
   - Enable SSL connections
   - Whitelist IP addresses

3. **API Security**
   - Rate limiting (10 req/sec per user)
   - CORS configuration
   - Input validation
   - SQL injection prevention

4. **Secrets Management**
   - Never commit .env files
   - Use secret managers (AWS Secrets, etc.)
   - Rotate keys regularly

## 📊 Monitoring & Logging

### Sentry Integration

1. **Install Sentry**
```bash
pip install sentry-sdk[fastapi]
```

2. **Configure**
```python
import sentry_sdk
sentry_sdk.init(dsn="your-sentry-dsn")
```

### Application Monitoring

- **Railway**: Built-in metrics
- **Render**: Dashboard monitoring
- **AWS**: CloudWatch

## 🔄 CI/CD Pipeline

### GitHub Actions Example

```yaml
name: Deploy Backend

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to Railway
        run: |
          npm install -g @railway/cli
          railway up
        env:
          RAILWAY_TOKEN: ${{ secrets.RAILWAY_TOKEN }}
```

## 🗄️ Database Migrations

1. **Before deployment**
```bash
# Create migration
alembic revision --autogenerate -m "production schema"

# Test locally
alembic upgrade head
```

2. **On production**
```bash
# SSH into server
ssh user@server

# Run migrations
cd /path/to/app
alembic upgrade head
```

## 📈 Scaling

### Backend Scaling

- **Horizontal**: Add more server instances
- **Vertical**: Increase server resources
- **Database**: Use connection pooling
- **Caching**: Add Redis for frequently accessed data

### Cost Optimization

- **Free tier options**:
  - Railway: $5/month free
  - Render: Free tier available
  - Supabase: Free PostgreSQL

- **Paid recommended** (for 1000+ users):
  - Railway Pro: ~$20/month
  - Database: ~$15/month
  - Total: ~$35/month

## 🆘 Troubleshooting

### Common Issues

**Database connection failed**
```bash
# Check DATABASE_URL format
# Ensure SSL mode if required
DATABASE_URL=postgresql://user:pass@host:5432/db?sslmode=require
```

**Plaid sandbox vs production**
```bash
# Make sure PLAID_ENV is set correctly
PLAID_ENV=production  # not 'sandbox'
```

**Stripe webhook not working**
```bash
# Verify webhook URL in Stripe dashboard
# Check STRIPE_WEBHOOK_SECRET matches
```

## ✅ Post-Deployment

- [ ] Test all API endpoints
- [ ] Verify Plaid production integration
- [ ] Test Stripe payments
- [ ] Monitor error logs
- [ ] Set up alerts
- [ ] Create backup schedule
- [ ] Document runbooks

---

**Need Help?** Create an issue on GitHub or contact support@budgetbuddy.com

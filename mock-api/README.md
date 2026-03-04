# Mock Weather API with HTTP 402

A Flask API that demonstrates the HTTP 402 Payment Required flow.

## Features

- Returns 402 on first request with payment details
- Accepts payment proof and returns weather data
- Recipient address is YOUR wallet (you pay yourself for demo)
- Real blockchain transactions via Payment Governor

## Setup

### Install Dependencies

```bash
cd mock-api
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Run the API

```bash
python app.py
```

The API will start on http://localhost:5000

## Endpoints

### GET /health

Health check endpoint.

```bash
curl http://localhost:5000/health
```

### GET /weather/:city

Get weather data for a city.

**First Request** (no payment):
```bash
curl http://localhost:5000/weather/London
```

Response: 402 Payment Required
```json
{
  "error": "Payment Required",
  "message": "Weather data for London requires payment",
  "payment_details": {
    "amount": "0.01",
    "recipient": "0x7ec0A72Cd385063408f05f45539AA940722097Dd",
    "token": "USDC",
    "network": "ethereum"
  }
}
```

**Retry with Payment Proof**:
```bash
curl http://localhost:5000/weather/London \
  -H "X-Payment-Proof: eyJ0eF9oYXNoIjogIjB4Li4uIn0="
```

Response: 200 OK
```json
{
  "city": "London",
  "temperature": 50,
  "condition": "Rainy",
  "humidity": 85,
  "wind_speed": 18,
  "timestamp": "2026-02-17T10:30:00",
  "payment_verified": true
}
```

## Integration with Payment Governor

### 1. Add API to Allowlist

```bash
aws dynamodb put-item \
  --table-name payment-governor-allowlist-dev \
  --item '{
    "url_pattern": {"S": "http://localhost:5000/*"},
    "added_by": {"S": "admin"},
    "added_at": {"N": "'$(date +%s)'"},
    "description": {"S": "Mock Weather API for demo"}
  }'
```

### 2. Test the Flow

The frontend will:
1. Call `/weather/London`
2. Get 402 response
3. Call Payment Governor Lambda
4. Governor executes USDC payment to YOUR address
5. Governor retries API with payment proof
6. API returns weather data

### 3. View Transaction on Etherscan

After payment, check:
https://sepolia.etherscan.io/address/0x7ec0A72Cd385063408f05f45539AA940722097Dd

You'll see the USDC transfer transaction!

## Why Pay Yourself?

For demo purposes, the recipient is your own wallet address. This means:
- You don't lose money (you're paying yourself)
- You can see real blockchain transactions
- You can verify on Etherscan
- The flow is identical to paying a third party

## Production Deployment

### Deploy to AWS Lambda

1. Create Lambda function
2. Use API Gateway for HTTP endpoint
3. Update allowlist with production URL

### Deploy to Heroku

```bash
heroku create weather-api-402
git push heroku main
```

### Deploy to Railway

```bash
railway init
railway up
```

## Environment Variables

- `PORT`: API port (default: 5000)
- `RECIPIENT_ADDRESS`: Payment recipient (default: your wallet)

## Testing

```bash
# Test health endpoint
curl http://localhost:5000/health

# Test 402 response
curl -v http://localhost:5000/weather/Tokyo

# Test with payment proof
curl http://localhost:5000/weather/Tokyo \
  -H "X-Payment-Proof: test-proof"
```

## Next Steps

1. Run the API locally
2. Update frontend to call this API
3. Add API URL to allowlist
4. Test the complete flow
5. See real transactions on Etherscan!

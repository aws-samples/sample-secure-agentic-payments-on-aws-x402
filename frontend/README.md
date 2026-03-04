# Payment Governor Demo Frontend

A Next.js application that visualizes the HTTP 402 payment flow with the Autonomous Payment Governor.

## Features

- 🎬 Real-time visualization of payment flow
- 🌤️ Mock weather API with 402 payment requirement
- ⛓️ Blockchain transaction simulation
- 📊 Step-by-step event timeline
- 🎨 Beautiful gradient UI

## Getting Started

### Install Dependencies

```bash
npm install
```

### Run Development Server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Build for Production

```bash
npm run build
npm start
```

## How It Works

1. **User Request**: User enters a city and requests weather data
2. **API Call**: Agent calls the weather API
3. **402 Response**: API returns 402 Payment Required with payment details
4. **Payment Authorization**: Agent requests payment from Payment Governor
5. **Validation**: Governor validates allowlist, budget, and agent authorization
6. **Payment Execution**: Governor signs and broadcasts USDC transaction
7. **Confirmation**: Transaction is confirmed on Ethereum Sepolia
8. **Retry with Proof**: Governor retries API with payment proof
9. **Success**: API returns weather data
10. **Delivery**: User receives weather information

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: CSS Modules
- **Deployment**: Vercel (recommended)

## Environment Variables

No environment variables required for the demo simulation.

For real integration with AWS Lambda:
- `NEXT_PUBLIC_LAMBDA_ENDPOINT`: Your Lambda function URL
- `NEXT_PUBLIC_AWS_REGION`: AWS region (default: us-east-1)

## Project Structure

```
frontend/
├── app/
│   ├── layout.tsx       # Root layout
│   ├── page.tsx         # Main demo page
│   ├── page.module.css  # Page styles
│   └── globals.css      # Global styles
├── package.json
├── tsconfig.json
└── next.config.js
```

## Customization

### Change Payment Amount

Edit the `paymentDetails` object in `app/page.tsx`:

```typescript
const paymentDetails = {
  amount: '0.10',  // Change this
  recipient: '0x0000000000000000000000000000000000000001',
  token: 'USDC',
  network: 'ethereum'
}
```

### Add More Steps

Add new steps in the `simulatePaymentFlow` function:

```typescript
addStep('actor', 'Action description', 'status', { details })
```

## License

MIT

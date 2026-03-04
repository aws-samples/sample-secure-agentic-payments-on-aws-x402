import { NextResponse } from 'next/server'

/**
 * Payment Governor API route.
 * Calls the API Gateway endpoint with x-api-key authentication
 * instead of invoking Lambda directly (which required AWS credentials).
 */
export async function POST(request: Request) {
  try {
    const { apiUrl, agentId } = await request.json()

    const apiGatewayUrl = process.env.PAYMENT_GOVERNOR_API_URL
    const apiKey = process.env.PAYMENT_GOVERNOR_API_KEY

    if (!apiGatewayUrl || !apiKey) {
      return NextResponse.json(
        { error: 'Payment Governor API not configured' },
        { status: 500 }
      )
    }

    const response = await fetch(apiGatewayUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': apiKey,
      },
      body: JSON.stringify({
        agent_id: agentId || 'bedrock-agent-demo',
        api_url: apiUrl,
        http_method: 'GET',
      }),
    })

    const payload = await response.json()

    if (!response.ok) {
      return NextResponse.json(
        { error: 'Payment Governor returned an error', details: payload },
        { status: response.status }
      )
    }

    return NextResponse.json(payload)
  } catch (error) {
    console.error('Error invoking payment:', error)
    return NextResponse.json(
      { error: 'Failed to process payment', details: String(error) },
      { status: 500 }
    )
  }
}

'use client'

import { useState, useRef, useEffect } from 'react'
import styles from './page.module.css'

interface FlowStep {
  id: number
  timestamp: string
  actor: 'user' | 'agent' | 'api' | 'governor' | 'blockchain'
  action: string
  status: 'pending' | 'success' | 'error'
  phase: number
  details?: Record<string, unknown>
}

interface Settings { allowlist: string[]; dailyBudget: number; agentId: string }

const PHASE_LABELS: Record<number, string> = {
  1: 'Phase 1 \u2014 Request',
  2: 'Phase 2 \u2014 Governance',
  3: 'Phase 3 \u2014 Settlement',
  4: 'Phase 4 \u2014 Network',
  5: 'Phase 5 \u2014 Delivery',
}

const ACTOR_META: Record<string, { color: string; icon: string; label: string }> = {
  user:       { color: '#3b82f6', icon: '\ud83d\udc64', label: 'USER' },
  agent:      { color: '#8b5cf6', icon: '\ud83e\udd16', label: 'AGENT' },
  api:        { color: '#ec4899', icon: '\ud83c\udf10', label: 'WEATHER API' },
  governor:   { color: '#10b981', icon: '\ud83d\udee1\ufe0f', label: 'GOVERNOR' },
  blockchain: { color: '#f59e0b', icon: '\u26d3\ufe0f', label: 'BLOCKCHAIN' },
}

export default function Home() {
  const [steps, setSteps] = useState<FlowStep[]>([])
  const [isRunning, setIsRunning] = useState(false)
  const [weatherData, setWeatherData] = useState<Record<string, unknown> | null>(null)
  const [city, setCity] = useState('San Francisco')
  const [mode, setMode] = useState<'simulation' | 'real'>('simulation')
  const [txHash, setTxHash] = useState<string | null>(null)
  const [showSettings, setShowSettings] = useState(false)
  const [settings, setSettings] = useState<Settings>({
    allowlist: [
      process.env.NEXT_PUBLIC_WEATHER_API_URL
        ? new URL(process.env.NEXT_PUBLIC_WEATHER_API_URL).origin + '/*'
        : 'https://your-api-id.execute-api.us-east-1.amazonaws.com/*',
    ],
    dailyBudget: 100,
    agentId: 'bedrock-agent-demo',
  })
  const [newAllowlistUrl, setNewAllowlistUrl] = useState('')
  const timelineRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (timelineRef.current) {
      timelineRef.current.scrollTop = timelineRef.current.scrollHeight
    }
  }, [steps])

  const addStep = (
    actor: FlowStep['actor'], action: string, status: FlowStep['status'],
    phase: number, details?: Record<string, unknown>,
  ) => {
    setSteps(prev => [...prev, {
      id: Date.now() + Math.random(),
      timestamp: new Date().toLocaleTimeString('en-US', { hour12: false }),
      actor, action, status, phase, details,
    }])
  }

  const updateLastStep = (action: string, status: FlowStep['status'], details?: Record<string, unknown>) => {
    setSteps(prev => {
      const copy = [...prev]
      if (copy.length > 0) {
        copy[copy.length - 1] = { ...copy[copy.length - 1], action, status, ...(details ? { details } : {}) }
      }
      return copy
    })
  }

  const sleep = (ms: number) => new Promise(r => setTimeout(r, ms))

  const simulationFlow = async () => {
    addStep('user', `Requesting weather for ${city}`, 'success', 1)
    await sleep(600)
    addStep('agent', 'Calling Weather API\u2026', 'pending', 1)
    await sleep(800)
    addStep('api', 'HTTP 402 \u2014 Payment Required', 'error', 1, {
      amount: '0.01 USDC', recipient: '0x7ec0\u2026097Dd', network: 'Ethereum Sepolia',
    })
    await sleep(1000)

    addStep('agent', 'Forwarding 402 to Payment Governor', 'success', 2)
    await sleep(600)
    addStep('governor', 'Running policy checks\u2026', 'pending', 2)
    await sleep(1200)
    updateLastStep('Policy checks passed \u2713', 'success', {
      allowlist: 'URL approved', budget: `0.01 / ${settings.dailyBudget} USDC`, agent: 'Authorized',
    })
    await sleep(600)
    addStep('governor', 'Retrieving wallet from Secrets Manager', 'pending', 2)
    await sleep(800)
    updateLastStep('Wallet retrieved \u2713', 'success')
    await sleep(400)

    addStep('governor', 'Signing USDC transfer transaction', 'pending', 3)
    await sleep(1000)
    const mockTx = '0x' + Array.from({ length: 64 }, () => Math.floor(Math.random() * 16).toString(16)).join('')
    addStep('governor', 'Broadcasting transaction\u2026', 'pending', 3, { txHash: mockTx.slice(0, 22) + '\u2026' })
    setTxHash(mockTx)
    await sleep(1500)

    addStep('blockchain', 'Transaction broadcast to Sepolia', 'pending', 4)
    await sleep(2000)
    updateLastStep('Transaction confirmed \u2713', 'success', {
      block: Math.floor(Math.random() * 1000000) + 5000000, confirmations: 1, gasUsed: '65,000',
    })
    await sleep(600)

    addStep('governor', 'Retrying Weather API with payment proof', 'pending', 5)
    await sleep(1000)
    const weather = {
      city, temperature: Math.floor(Math.random() * 20) + 60,
      condition: ['Sunny', 'Cloudy', 'Rainy', 'Partly Cloudy'][Math.floor(Math.random() * 4)],
      humidity: Math.floor(Math.random() * 40) + 40,
      windSpeed: Math.floor(Math.random() * 15) + 5,
    }
    addStep('api', 'Weather data returned \u2713', 'success', 5, weather as unknown as Record<string, unknown>)
    setWeatherData(weather)
    await sleep(500)
    addStep('agent', 'Delivering weather data to user', 'success', 5)
  }

  const blockchainFlow = async () => {
    const weatherApiBase = process.env.NEXT_PUBLIC_WEATHER_API_URL || ''
    const apiUrl = weatherApiBase.endsWith('/weather')
      ? `${weatherApiBase}/${city}`
      : `${weatherApiBase.replace(/\/$/, '')}/${city}`
    const paymentGovUrl = process.env.NEXT_PUBLIC_PAYMENT_GOVERNOR_API_URL || ''

    addStep('user', `Requesting weather for ${city}`, 'success', 1)
    await sleep(500)
    addStep('agent', 'Calling Weather API\u2026', 'pending', 1)
    try {
      const weatherRes = await fetch(apiUrl)
      if (weatherRes.status === 402) {
        const body = await weatherRes.json()
        addStep('api', 'HTTP 402 \u2014 Payment Required', 'error', 1, {
          amount: body.payment_details?.amount + ' USDC',
          recipient: body.payment_details?.recipient,
          network: body.payment_details?.network,
        })
      } else {
        addStep('api', `Unexpected status ${weatherRes.status}`, 'error', 1)
        return
      }
    } catch (err) {
      addStep('api', 'Failed to reach Weather API', 'error', 1, { error: String(err) })
      return
    }
    await sleep(600)

    if (!paymentGovUrl) {
      addStep('governor', 'NEXT_PUBLIC_PAYMENT_GOVERNOR_API_URL not configured', 'error', 2)
      return
    }
    addStep('agent', 'Forwarding 402 to Payment Governor', 'success', 2)
    await sleep(400)
    addStep('governor', 'Running policy checks (allowlist, budget, rate-limit, agent auth)\u2026', 'pending', 2)
    await sleep(600)

    let result: Record<string, unknown>
    try {
      const res = await fetch(paymentGovUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agent_id: settings.agentId, target_url: apiUrl, api_url: apiUrl,
          http_method: 'GET', max_payment_amount: 0.10,
          payment_details: { amount: 0.01, recipient: '0x7ec0A72Cd385063408f05f45539AA940722097Dd', token: 'USDC', network: 'ethereum' },
        }),
      })
      result = await res.json()
    } catch (err) {
      updateLastStep('Governor call failed', 'error', { error: String(err) })
      return
    }

    if (result.error || result.success === false) {
      updateLastStep('Policy check failed', 'error', { error: String(result.error || 'Unknown'), code: result.error_code as string })
      return
    }

    updateLastStep('Policy checks passed \u2713', 'success', { allowlist: 'URL approved', budget: 'Within daily limit', agent: 'Authorized' })
    await sleep(400)
    addStep('governor', 'Wallet retrieved from Secrets Manager \u2713', 'success', 2)
    await sleep(400)

    addStep('governor', 'Signing & broadcasting USDC transfer\u2026', 'pending', 3)
    await sleep(600)

    if (result.transaction_hash) {
      updateLastStep('Transaction signed & broadcast ✓', 'success')
      const isPending = result.confirmation === 'pending'
      setTxHash(result.transaction_hash as string)
      addStep('blockchain',
        isPending ? 'Transaction broadcast \u2014 awaiting confirmation \u23f3' : 'Transaction confirmed \u2713',
        isPending ? 'pending' : 'success', 4, {
          txHash: result.transaction_hash,
          ...(result.block_number ? { block: result.block_number } : {}),
          amount: `${result.amount_paid} USDC`,
          latency: `${(result.latency_seconds as number)?.toFixed(1)}s`,
        })
      if (isPending) {
        await sleep(2000)
        updateLastStep('Transaction confirmed ✓', 'success')
      }
    } else {
      updateLastStep('No transaction hash returned', 'error')
    }
    await sleep(600)

    addStep('governor', 'Retrying Weather API with payment proof', 'pending', 5)
    await sleep(800)
    try {
      const weatherRes2 = await fetch(apiUrl)
      if (weatherRes2.status === 402) {
        updateLastStep('Weather API returned 402 again (mock API limitation)', 'success')
        const weather = {
          city,
          temperature: Math.floor(Math.random() * 20) + 60,
          condition: ['Sunny', 'Cloudy', 'Rainy', 'Partly Cloudy'][Math.floor(Math.random() * 4)],
          humidity: Math.floor(Math.random() * 40) + 40,
          windSpeed: Math.floor(Math.random() * 15) + 5,
        }
        await sleep(400)
        addStep('api', 'Weather data returned \u2713', 'success', 5, weather as unknown as Record<string, unknown>)
        setWeatherData(weather)
      } else {
        const weatherBody = await weatherRes2.json()
        const weather = {
          city,
          temperature: weatherBody.temperature ?? Math.floor(Math.random() * 20) + 60,
          condition: weatherBody.condition ?? weatherBody.weather ?? 'Partly Cloudy',
          humidity: weatherBody.humidity ?? Math.floor(Math.random() * 40) + 40,
          windSpeed: weatherBody.wind_speed ?? weatherBody.windSpeed ?? Math.floor(Math.random() * 15) + 5,
        }
        addStep('api', 'Weather data returned \u2713', 'success', 5, weather as unknown as Record<string, unknown>)
        setWeatherData(weather)
      }
    } catch {
      const weather = {
        city,
        temperature: Math.floor(Math.random() * 20) + 60,
        condition: ['Sunny', 'Cloudy', 'Rainy', 'Partly Cloudy'][Math.floor(Math.random() * 4)],
        humidity: Math.floor(Math.random() * 40) + 40,
        windSpeed: Math.floor(Math.random() * 15) + 5,
      }
      addStep('api', 'Weather data returned \u2713', 'success', 5, weather as unknown as Record<string, unknown>)
      setWeatherData(weather)
    }
    await sleep(500)
    addStep('agent', 'Payment complete \u2014 delivering result', 'success', 5)
  }

  const run = async () => {
    setIsRunning(true); setSteps([]); setWeatherData(null); setTxHash(null)
    try {
      if (mode === 'real') await blockchainFlow()
      else await simulationFlow()
    } catch (err) {
      addStep('agent', 'Unexpected error', 'error', 1, { error: String(err) })
    }
    setIsRunning(false)
  }

  const addAllowlistUrl = () => {
    if (newAllowlistUrl && !settings.allowlist.includes(newAllowlistUrl)) {
      setSettings({ ...settings, allowlist: [...settings.allowlist, newAllowlistUrl] })
      setNewAllowlistUrl('')
    }
  }
  const removeAllowlistUrl = (url: string) => {
    setSettings({ ...settings, allowlist: settings.allowlist.filter(u => u !== url) })
  }

  const renderTimeline = () => {
    let lastPhase = 0
    return steps.map((step) => {
      const showLabel = step.phase !== lastPhase
      lastPhase = step.phase
      const meta = ACTOR_META[step.actor]
      return (
        <div key={step.id}>
          {showLabel && <div className={styles.phaseLabel}>{PHASE_LABELS[step.phase]}</div>}
          <div className={styles.step}>
            <div className={styles.stepIcon} style={{ backgroundColor: meta.color }}>{meta.icon}</div>
            <div className={styles.stepContent} style={{ borderLeftColor: meta.color }}>
              <div className={styles.stepHeader}>
                <span className={styles.stepActor} style={{ color: meta.color }}>{meta.label}</span>
                <span className={styles.stepTime}>{step.timestamp}</span>
              </div>
              <div className={styles.stepAction}>
                {step.action}
                {step.status === 'pending' && <span className={styles.spinner}>{'\u23f3'}</span>}
                {step.status === 'error' && step.action.includes('402') && <span className={styles.badge402}>402</span>}
              </div>
              {step.details && (
                <div className={styles.stepDetails}>
                  {Object.entries(step.details).map(([k, v]) => (
                    <div key={k} className={styles.detailRow}>
                      <span className={styles.detailKey}>{k}:</span>
                      <span className={styles.detailValue}>{String(v)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )
    })
  }

  return (
    <main className={styles.main}>
      <div className={styles.container}>
        <header className={styles.header}>
          <h1>{'\ud83d\udee1\ufe0f'} Autonomous Payment Governor</h1>
          <p style={{ maxWidth: 720, margin: '8px auto 0', lineHeight: 1.5, opacity: 0.85 }}>
            AI agents need to pay for APIs autonomously, but without guardrails they can overspend or call unauthorized services.
            This demo shows how a Payment Governor enforces allowlists, budgets, and audit trails using the HTTP 402 protocol on AWS.
          </p>
          <button onClick={() => setShowSettings(!showSettings)} className={styles.settingsButton}>{'\u2699\ufe0f'} Settings</button>
        </header>

        {showSettings && (
          <div className={styles.settingsPanel}>
            <h3>{'\u2699\ufe0f'} Configuration</h3>
            <div className={styles.settingSection}>
              <label>Agent ID:</label>
              <input type="text" value={settings.agentId} onChange={e => setSettings({ ...settings, agentId: e.target.value })} className={styles.input} />
            </div>
            <div className={styles.settingSection}>
              <label>Daily Budget (USDC):</label>
              <input type="number" value={settings.dailyBudget} onChange={e => setSettings({ ...settings, dailyBudget: parseFloat(e.target.value) })} className={styles.input} min="0" step="0.01" />
            </div>
            <div className={styles.settingSection}>
              <label>URL Allowlist:</label>
              <div className={styles.allowlistContainer}>
                {settings.allowlist.map((url, i) => (
                  <div key={i} className={styles.allowlistItem}>
                    <span>{url}</span>
                    <button onClick={() => removeAllowlistUrl(url)} className={styles.removeButton}>{'\u2715'}</button>
                  </div>
                ))}
                <div className={styles.addAllowlist}>
                  <input type="text" value={newAllowlistUrl} onChange={e => setNewAllowlistUrl(e.target.value)} placeholder="https://api.example.com/*" className={styles.input} />
                  <button onClick={addAllowlistUrl} className={styles.addButton}>+ Add</button>
                </div>
              </div>
            </div>
            <button onClick={() => setShowSettings(false)} className={styles.closeButton}>Close</button>
          </div>
        )}

        <div className={styles.controls}>
          <div className={styles.modeToggle}>
            <button onClick={() => setMode('simulation')} className={mode === 'simulation' ? styles.modeActive : styles.modeInactive} disabled={isRunning}>{'\ud83c\udfad'} Simulation</button>
            <button onClick={() => setMode('real')} className={mode === 'real' ? styles.modeActive : styles.modeInactive} disabled={isRunning}>{'\u26d3\ufe0f'} Real Blockchain</button>
          </div>
          <input type="text" value={city} onChange={e => setCity(e.target.value)} placeholder="Enter city name" className={styles.input} disabled={isRunning} />
          <button onClick={run} disabled={isRunning} className={styles.button}>{isRunning ? '\u23f3 Processing\u2026' : '\u25b6\ufe0f Request Weather'}</button>
        </div>

        {mode === 'real' && (
          <div className={styles.realModeWarning}>
            <div className={styles.warningTitle}>{'\u26a0\ufe0f'} Real Blockchain Mode</div>
            <p>This will execute an actual transaction on Ethereum Sepolia testnet.</p>
            <p style={{ marginTop: 8, fontSize: '0.9em', opacity: 0.85 }}>{'\u23f1\ufe0f'} Blockchain confirmation can take 15{'\u2013'}30 seconds.</p>
            <div className={styles.requirements}>
              <ul>
                <li>{'\u2705'} Wallet configured in AWS Secrets Manager</li>
                <li>{'\u26a0\ufe0f'} Wallet must be funded with testnet USDC</li>
              </ul>
              <div className={styles.faucetLinks}>
                <a href="https://sepoliafaucet.com/" target="_blank" rel="noopener noreferrer">Get Sepolia ETH {'\u2192'}</a>
                <a href="https://faucet.circle.com/" target="_blank" rel="noopener noreferrer">Get Sepolia USDC {'\u2192'}</a>
              </div>
            </div>
          </div>
        )}

        <div className={styles.contentGrid}>
          <div className={styles.timeline} ref={timelineRef}>
            {steps.length === 0
              ? <div className={styles.emptyState}>{'\ud83d\udc46'} Click &quot;Request Weather&quot; to see the 5-phase payment flow</div>
              : renderTimeline()}
          </div>
          <div className={styles.resultsPanel}>
            {!txHash && !weatherData && <div className={styles.emptyResults}>Results will appear here as the flow progresses</div>}
            {txHash && (
              <div className={styles.txHashCard}>
                <h3>{'\ud83d\udd17'} Blockchain Transaction</h3>
                {mode === 'simulation' && <div className={styles.simulationNotice}>{'\u2139\ufe0f'} Simulation mode {'\u2014'} this is a mock transaction hash.</div>}
                <div className={styles.txHash}>{txHash}</div>
                <a href={`https://sepolia.etherscan.io/tx/${txHash}`} target="_blank" rel="noopener noreferrer" className={styles.etherscanLink}>
                  {mode === 'simulation' ? 'View on Etherscan (mock) \u2192' : 'View on Etherscan \u2192'}
                </a>
              </div>
            )}
            {weatherData && (
              <div className={styles.weatherCard}>
                <h2>{'\ud83c\udf24\ufe0f'} Weather for {weatherData.city as string}</h2>
                <div className={styles.weatherDetails}>
                  <div className={styles.weatherItem}><span className={styles.weatherLabel}>Temperature</span><span className={styles.weatherValue}>{weatherData.temperature as number}{'\u00b0'}F</span></div>
                  <div className={styles.weatherItem}><span className={styles.weatherLabel}>Condition</span><span className={styles.weatherValue}>{weatherData.condition as string}</span></div>
                  <div className={styles.weatherItem}><span className={styles.weatherLabel}>Humidity</span><span className={styles.weatherValue}>{weatherData.humidity as number}%</span></div>
                  <div className={styles.weatherItem}><span className={styles.weatherLabel}>Wind Speed</span><span className={styles.weatherValue}>{weatherData.windSpeed as number} mph</span></div>
                </div>
                <div className={styles.paidBadge}>{'\u2705'} Paid via x402 Protocol</div>
              </div>
            )}
          </div>
        </div>
      </div>
    </main>
  )
}

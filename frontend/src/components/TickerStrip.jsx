// Static market ticker strip — decorative, no live data required.
const TICKERS = [
  { sym: 'AAPL',  price: '213.32', chg: '+1.24%', up: true  },
  { sym: 'MSFT',  price: '432.15', chg: '+0.87%', up: true  },
  { sym: 'GOOGL', price: '178.42', chg: '-0.31%', up: false },
  { sym: 'TSLA',  price: '248.77', chg: '+3.14%', up: true  },
  { sym: 'NVDA',  price: '131.26', chg: '+2.56%', up: true  },
  { sym: 'AMZN',  price: '205.93', chg: '-0.18%', up: false },
  { sym: 'META',  price: '614.80', chg: '+1.02%', up: true  },
  { sym: 'JPM',   price: '253.40', chg: '+0.44%', up: true  },
  { sym: 'XOM',   price: '109.18', chg: '-0.62%', up: false },
  { sym: 'BRK.B', price: '461.25', chg: '+0.19%', up: true  },
]

export default function TickerStrip() {
  return (
    <div className="ticker-strip" aria-hidden="true">
      {TICKERS.map(t => (
        <span key={t.sym} className="ticker-item">
          <span className="ticker-sym">{t.sym}</span>
          <span>{t.price}</span>
          <span className={t.up ? 'ticker-up' : 'ticker-dn'}>{t.chg}</span>
        </span>
      ))}
    </div>
  )
}

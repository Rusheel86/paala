import { useEffect, useMemo, useState } from 'react'
import { CircleMarker, MapContainer, TileLayer, Tooltip, useMap } from 'react-leaflet'
import type { LatLngBoundsExpression } from 'leaflet'
import type { Pin } from './types'
import { pct, oddsMult, riskColor, STOPS } from './scale'

function Fit({ bounds }: { bounds: LatLngBoundsExpression }) {
  const map = useMap()
  useEffect(() => { map.invalidateSize(); map.fitBounds(bounds, { padding: [30, 30] }) }, [map, bounds])
  return null
}

export default function MapPanel({ pins, hover, setHover, flash }: { pins: Pin[]; hover: string | null; setHover: (p: string | null) => void; flash: Record<string, number> }) {
  const [mode, setMode] = useState<'final' | 'model'>('final')
  const bounds = useMemo<LatLngBoundsExpression>(() => pins.map((p) => [p.lat, p.lon] as [number, number]), [pins])
  const grad = `linear-gradient(90deg, ${STOPS.map(([p, c]) => `${c} ${(p / 0.8) * 100}%`).join(', ')})`
  return (
    <>
      <div className="map-tools">
        <div className="seg" role="group" aria-label="What the map colours show">
          <button aria-pressed={mode === 'final'} onClick={() => setMode('final')}>With farmer answers</button>
          <button aria-pressed={mode === 'model'} onClick={() => setMode('model')}>Forecast model only</button>
        </div>
        <p className="hint">{mode === 'final' ? 'Colour = P(frost) after each PIN’s learned correction.' : 'Colour = P(frost) from the forecast model, before any farmer answers.'} Circle size = farmers.</p>
      </div>
      <div className="map-wrap">
        <MapContainer center={[29.6, 73.6]} zoom={8} scrollWheelZoom={false} className="map" aria-label="Map of frost probability by PIN code">
          <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
          <Fit bounds={bounds} />
          {pins.map((p) => {
            const v = mode === 'final' ? p.p_final : p.p_model
            const hot = hover === p.pincode
            return (
              <CircleMarker key={p.pincode + (flash[p.pincode] ?? '')} center={[p.lat, p.lon]} radius={7 + Math.sqrt(p.farmers) * 1.7}
                pathOptions={{ color: hot ? '#17262E' : '#35505E', weight: hot ? 3 : 1.5, fillColor: riskColor(v), fillOpacity: 0.9, className: flash[p.pincode] ? 'pin pulse' : 'pin' }}
                eventHandlers={{ mouseover: () => setHover(p.pincode), mouseout: () => setHover(null) }}>
                <Tooltip direction="top" offset={[0, -4]}>
                  <div className="tt">
                    <strong>{p.pincode}</strong>
                    <div>P(frost) tonight <b>{pct(p.p_final)}</b> <span className="mu">(model {pct(p.p_model)})</span></div>
                    <div>{p.farmers} farmers, {p.called} called</div>
                    <div>Answers: {p.answers_yes} frost, {p.answers_no} none</div>
                    <div>Local shift {p.shift >= 0 ? '+' : ''}{p.shift.toFixed(2)} <span className="mu">(odds x{oddsMult(p.shift).toFixed(1)})</span></div>
                  </div>
                </Tooltip>
              </CircleMarker>
            )
          })}
        </MapContainer>
        <div className="legend" aria-label="Legend: probability of frost">
          <span className="lg-title">P(frost) tonight</span>
          <div className="bar" style={{ background: grad }} />
          <div className="ticks"><span>0</span><span style={{ left: '25%' }}>20%</span><span style={{ left: '37.5%' }}>30%</span><span style={{ left: '62.5%' }}>50%</span><span style={{ left: '100%' }}>80%+</span></div>
          <span className="lg-note">Farmers are called at 20% (potato, vegetables) or 30% (mustard, chickpea).</span>
        </div>
      </div>
    </>
  )
}

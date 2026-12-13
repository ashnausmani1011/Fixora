
import { useEffect, useState } from 'react'
import {
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  useMapEvents,
} from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

type LocationValue = {
  latitude: number
  longitude: number
  address: string
}

type LocationPickerProps = {
  onLocationSelect: (location: LocationValue) => void
  initialLocation?: LocationValue | null
  initialAddress?: string | null
}

type SearchResult = {
  lat: string
  lon: string
  display_name: string
}

const defaultPosition: [number, number] = [19.076, 72.8777]

const markerIcon = L.divIcon({
  className: '',
  html: `
    <div style="
      width: 22px;
      height: 22px;
      background: #6d5dfc;
      border: 3px solid white;
      border-radius: 50%;
      box-shadow: 0 2px 8px rgba(0,0,0,0.35);
    "></div>
  `,
  iconSize: [28, 28],
  iconAnchor: [14, 14],
})

function MapUpdater({ position }: { position: [number, number] }) {
  const map = useMap()

  useEffect(() => {
    map.setView(position, map.getZoom())
  }, [map, position])

  return null
}

function MapClickHandler({
  onSelect,
}: {
  onSelect: (latitude: number, longitude: number) => void
}) {
  useMapEvents({
    click(event) {
      onSelect(event.latlng.lat, event.latlng.lng)
    },
  })

  return null
}

export default function LocationPicker({
  onLocationSelect,
  initialLocation,
  initialAddress,
}: LocationPickerProps) {
  const [position, setPosition] = useState<[number, number]>(
    initialLocation
      ? [initialLocation.latitude, initialLocation.longitude]
      : defaultPosition,
  )

  const [address, setAddress] = useState(
    initialLocation?.address ?? '',
  )
  const [searchQuery, setSearchQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!initialLocation) return

    setPosition([
      initialLocation.latitude,
      initialLocation.longitude,
    ])
    setAddress(initialLocation.address)
  }, [
    initialLocation?.latitude,
    initialLocation?.longitude,
    initialLocation?.address,
  ])

  useEffect(() => {
  if (!initialAddress?.trim() || initialLocation) return

  let cancelled = false

  const loadAddress = async () => {
    try {
      setLoading(true)
      setError('')

      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${encodeURIComponent(initialAddress)}`,
      )

      if (!response.ok) throw new Error('Location lookup failed')

      const results: SearchResult[] = await response.json()

      if (cancelled) return

      if (results.length === 0) {
        setError('Location not found. Please select it on the map.')
        return
      }

      const result = results[0]
      const latitude = Number(result.lat)
      const longitude = Number(result.lon)

      setPosition([latitude, longitude])
      setAddress(result.display_name)

      onLocationSelect({
        latitude,
        longitude,
        address: result.display_name,
      })
    } catch {
      if (!cancelled) {
        setError('Unable to locate address. Please select it on the map.')
      }
    } finally {
      if (!cancelled) setLoading(false)
    }
  }

  void loadAddress()

  return () => {
    cancelled = true
  }
}, [initialAddress, initialLocation, onLocationSelect])

  const reverseGeocode = async (
    latitude: number,
    longitude: number,
  ) => {
    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}`,
      )

      if (!response.ok) {
        throw new Error('Address lookup failed')
      }

      const data = await response.json()
      return data.display_name || 'Selected map location'
    } catch {
      return 'Selected map location'
    }
  }

  const selectLocation = async (
    latitude: number,
    longitude: number,
    knownAddress?: string,
  ) => {
    const newPosition: [number, number] = [
      latitude,
      longitude,
    ]

    setPosition(newPosition)
    setError('')

    const selectedAddress =
      knownAddress ||
      (await reverseGeocode(latitude, longitude))

    setAddress(selectedAddress)

    onLocationSelect({
      latitude,
      longitude,
      address: selectedAddress,
    })
  }

  const handleSearch = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()

    if (!searchQuery.trim()) {
      setError('Please enter a location to search.')
      return
    }

    try {
      setLoading(true)
      setError('')

      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${encodeURIComponent(searchQuery)}`,
      )

      if (!response.ok) {
        throw new Error('Search request failed')
      }

      const results: SearchResult[] = await response.json()

      if (results.length === 0) {
        setError('Location not found. Try another search.')
        return
      }

      const result = results[0]

      await selectLocation(
        Number(result.lat),
        Number(result.lon),
        result.display_name,
      )
    } catch {
      setError('Unable to search right now. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleCurrentLocation = () => {
    setError('')

    if (!navigator.geolocation) {
      setError('Your browser does not support location detection.')
      return
    }

    setLoading(true)

    navigator.geolocation.getCurrentPosition(
      async (location) => {
        try {
          await selectLocation(
            location.coords.latitude,
            location.coords.longitude,
          )
        } finally {
          setLoading(false)
        }
      },
      () => {
        setError(
          'Unable to access your location. Please allow location permission or search manually.',
        )
        setLoading(false)
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
      },
    )
  }

  const handleMarkerDrag = async (
    event: L.DragEndEvent,
  ) => {
    const marker = event.target
    const coordinates = marker.getLatLng()

    await selectLocation(
      coordinates.lat,
      coordinates.lng,
    )
  }

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: '14px',
        width: '100%',
      }}
    >
      <form
        onSubmit={handleSearch}
        style={{
          display: 'flex',
          gap: '8px',
          flexWrap: 'wrap',
        }}
      >
        <input
          type="text"
          value={searchQuery}
          onChange={(event) => setSearchQuery(event.target.value)}
          placeholder="Search area, building or landmark..."
          style={{
            flex: '1',
            minWidth: '180px',
            padding: '12px 14px',
            border: '1px solid #dfe1eb',
            borderRadius: '10px',
            fontSize: '14px',
            outline: 'none',
          }}
        />

        <button
          type="submit"
          disabled={loading}
          style={{
            padding: '12px 18px',
            border: 'none',
            borderRadius: '10px',
            background: '#6d5dfc',
            color: 'white',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      <button
        type="button"
        onClick={handleCurrentLocation}
        disabled={loading}
        style={{
          alignSelf: 'flex-start',
          padding: '10px 14px',
          border: '1px solid #dedafc',
          borderRadius: '10px',
          background: '#f5f3ff',
          color: '#5b4be0',
          fontWeight: 600,
          cursor: 'pointer',
        }}
      >
        Use My Current Location
      </button>

      {error && (
        <p style={{ color: '#dc2626', fontSize: '13px', margin: 0 }}>
          {error}
        </p>
      )}

      <div
        style={{
          height: '350px',
          width: '100%',
          borderRadius: '14px',
          overflow: 'hidden',
          border: '1px solid #e5e7eb',
        }}
      >
        <MapContainer
          center={position}
          zoom={13}
          scrollWheelZoom
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <MapUpdater position={position} />

          <MapClickHandler
            onSelect={(latitude, longitude) => {
              void selectLocation(latitude, longitude)
            }}
          />

          <Marker
            position={position}
            icon={markerIcon}
            draggable
            eventHandlers={{
              dragend: handleMarkerDrag,
            }}
          />
        </MapContainer>
      </div>

      <p style={{ fontSize: '13px', color: '#6b7280', margin: 0 }}>
        Search for a place, click anywhere on the map, or drag the
        marker to select your pickup location.
      </p>

      {address && (
        <div
          style={{
            padding: '14px',
            borderRadius: '10px',
            background: '#f5f3ff',
            border: '1px solid #e5e0ff',
          }}
        >
          <div
            style={{
              fontSize: '12px',
              fontWeight: 700,
              color: '#6d5dfc',
              marginBottom: '5px',
            }}
          >
            SELECTED PICKUP LOCATION
          </div>

          <div style={{ fontSize: '14px', color: '#27243a' }}>
            {address}
          </div>
        </div>
      )}
    </div>
  )
}

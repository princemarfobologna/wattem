import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import { apiClient } from '@/App';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet';
import { Checkbox } from '@/components/ui/checkbox';
import { Slider } from '@/components/ui/slider';
import { 
  Search, Filter, MapPin, Zap, Navigation, X,
  Home, Map, User, ChevronDown, Wifi, Coffee, Car
} from 'lucide-react';

// Fix for default markers
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Custom marker icons
const createCustomIcon = (status) => {
  const colors = {
    available: '#10B981',
    charging: '#3B82F6',
    busy: '#F59E0B',
    offline: '#EF4444',
  };

  return L.divIcon({
    className: 'custom-marker',
    html: `
      <div style="
        width: 36px;
        height: 36px;
        background: ${colors[status] || '#64748B'};
        border: 3px solid white;
        border-radius: 50%;
        box-shadow: 0 2px 8px ${colors[status]}66;
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="white">
          <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>
        </svg>
      </div>
    `,
    iconSize: [36, 36],
    iconAnchor: [18, 36],
    popupAnchor: [0, -36],
  });
};

// Map center component
const MapCenterHandler = ({ center }) => {
  const map = useMap();
  useEffect(() => {
    if (center) {
      map.setView([center.lat, center.lng], 12);
    }
  }, [center, map]);
  return null;
};

const StationMap = () => {
  const [stations, setStations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStation, setSelectedStation] = useState(null);
  const [userLocation, setUserLocation] = useState({ lat: 33.5715, lng: -7.6471 });
  const [filters, setFilters] = useState({
    connectorTypes: [],
    minPower: 0,
    maxPrice: 10,
    amenities: [],
    radius: 50
  });
  const [showFilters, setShowFilters] = useState(false);
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const mapRef = useRef(null);

  const connectorTypes = ['Type2', 'CCS2', 'CHAdeMO', 'Type1', 'Tesla'];
  const amenitiesList = ['WiFi', 'Restaurant', 'Coffee', 'Parking', 'Restroom', '24/7'];

  useEffect(() => {
    if (searchParams.get('filter') === 'true') {
      setShowFilters(true);
    }

    // Get user location
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setUserLocation({
            lat: position.coords.latitude,
            lng: position.coords.longitude
          });
        },
        () => {
          console.log('Using default location');
        }
      );
    }
  }, [searchParams]);

  useEffect(() => {
    fetchStations();
  }, [userLocation, filters]);

  const fetchStations = async () => {
    try {
      const params = new URLSearchParams();
      params.append('lat', userLocation.lat);
      params.append('lng', userLocation.lng);
      params.append('radius', filters.radius);
      
      if (filters.connectorTypes.length > 0) {
        params.append('connector_type', filters.connectorTypes[0]);
      }
      if (filters.minPower > 0) {
        params.append('min_power', filters.minPower);
      }
      if (filters.maxPrice < 10) {
        params.append('max_price', filters.maxPrice);
      }
      if (filters.amenities.length > 0) {
        params.append('amenity', filters.amenities[0]);
      }

      const response = await apiClient.get(`/stations?${params.toString()}`);
      setStations(response.data);
    } catch (error) {
      console.error('Error fetching stations:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStationStatus = (station) => {
    const available = station.connectors?.some(c => c.status === 'available');
    const charging = station.connectors?.some(c => c.status === 'charging');
    if (available) return 'available';
    if (charging) return 'charging';
    return 'busy';
  };

  const filteredStations = stations.filter(station =>
    station.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    station.location?.city?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="h-screen flex flex-col bg-slate-50">
      {/* Header */}
      <div className="absolute top-0 left-0 right-0 z-[1000] p-4 bg-gradient-to-b from-white via-white/95 to-transparent pb-8">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <Input
              placeholder="Search stations..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-12 pr-4 h-12 bg-white shadow-lg border-0 rounded-xl"
              data-testid="map-search-input"
            />
          </div>
          <Sheet open={showFilters} onOpenChange={setShowFilters}>
            <SheetTrigger asChild>
              <Button 
                variant="outline" 
                size="icon" 
                className="w-12 h-12 bg-white shadow-lg border-0 rounded-xl"
                data-testid="filter-btn"
              >
                <Filter className="w-5 h-5" />
              </Button>
            </SheetTrigger>
            <SheetContent side="bottom" className="h-[70vh] rounded-t-3xl">
              <SheetHeader>
                <SheetTitle className="text-left font-heading">Filter Stations</SheetTitle>
              </SheetHeader>
              <div className="mt-6 space-y-6 overflow-y-auto">
                {/* Connector Types */}
                <div>
                  <h4 className="font-medium mb-3">Connector Type</h4>
                  <div className="flex flex-wrap gap-2">
                    {connectorTypes.map((type) => (
                      <Button
                        key={type}
                        variant={filters.connectorTypes.includes(type) ? 'default' : 'outline'}
                        size="sm"
                        onClick={() => {
                          setFilters(prev => ({
                            ...prev,
                            connectorTypes: prev.connectorTypes.includes(type)
                              ? prev.connectorTypes.filter(t => t !== type)
                              : [...prev.connectorTypes, type]
                          }));
                        }}
                        className="rounded-full"
                        data-testid={`filter-connector-${type}`}
                      >
                        {type}
                      </Button>
                    ))}
                  </div>
                </div>

                {/* Power Range */}
                <div>
                  <h4 className="font-medium mb-3">Minimum Power: {filters.minPower} kW</h4>
                  <Slider
                    value={[filters.minPower]}
                    onValueChange={([value]) => setFilters(prev => ({ ...prev, minPower: value }))}
                    max={350}
                    step={10}
                    className="w-full"
                    data-testid="filter-power-slider"
                  />
                </div>

                {/* Price Range */}
                <div>
                  <h4 className="font-medium mb-3">Max Price: {filters.maxPrice} MAD/kWh</h4>
                  <Slider
                    value={[filters.maxPrice]}
                    onValueChange={([value]) => setFilters(prev => ({ ...prev, maxPrice: value }))}
                    max={10}
                    step={0.5}
                    className="w-full"
                    data-testid="filter-price-slider"
                  />
                </div>

                {/* Search Radius */}
                <div>
                  <h4 className="font-medium mb-3">Search Radius: {filters.radius} km</h4>
                  <Slider
                    value={[filters.radius]}
                    onValueChange={([value]) => setFilters(prev => ({ ...prev, radius: value }))}
                    max={100}
                    min={5}
                    step={5}
                    className="w-full"
                    data-testid="filter-radius-slider"
                  />
                </div>

                {/* Amenities */}
                <div>
                  <h4 className="font-medium mb-3">Amenities</h4>
                  <div className="flex flex-wrap gap-2">
                    {amenitiesList.map((amenity) => (
                      <Button
                        key={amenity}
                        variant={filters.amenities.includes(amenity) ? 'default' : 'outline'}
                        size="sm"
                        onClick={() => {
                          setFilters(prev => ({
                            ...prev,
                            amenities: prev.amenities.includes(amenity)
                              ? prev.amenities.filter(a => a !== amenity)
                              : [...prev.amenities, amenity]
                          }));
                        }}
                        className="rounded-full"
                        data-testid={`filter-amenity-${amenity}`}
                      >
                        {amenity}
                      </Button>
                    ))}
                  </div>
                </div>

                {/* Apply Button */}
                <Button 
                  className="w-full h-12 bg-indigo-600 hover:bg-indigo-700"
                  onClick={() => setShowFilters(false)}
                  data-testid="apply-filters-btn"
                >
                  Apply Filters ({filteredStations.length} stations)
                </Button>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>

      {/* Map */}
      <div className="flex-1 relative">
        <MapContainer
          ref={mapRef}
          center={[userLocation.lat, userLocation.lng]}
          zoom={12}
          className="h-full w-full"
          zoomControl={false}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <MapCenterHandler center={userLocation} />
          
          {/* User Location Marker */}
          <Marker
            position={[userLocation.lat, userLocation.lng]}
            icon={L.divIcon({
              className: 'user-marker',
              html: `
                <div style="
                  width: 20px;
                  height: 20px;
                  background: #4F46E5;
                  border: 3px solid white;
                  border-radius: 50%;
                  box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.3);
                "></div>
              `,
              iconSize: [20, 20],
              iconAnchor: [10, 10],
            })}
          />

          {/* Station Markers */}
          {filteredStations.map((station) => (
            <Marker
              key={station.id}
              position={[station.location.latitude, station.location.longitude]}
              icon={createCustomIcon(getStationStatus(station))}
              eventHandlers={{
                click: () => setSelectedStation(station)
              }}
            >
              <Popup>
                <div className="p-2 min-w-[200px]">
                  <h3 className="font-semibold">{station.name}</h3>
                  <p className="text-sm text-slate-500">{station.location?.city}</p>
                  <div className="mt-2 flex gap-1">
                    {station.connectors?.slice(0, 2).map((c) => (
                      <Badge key={c.id} variant="outline" className="text-xs">
                        {c.connector_type}
                      </Badge>
                    ))}
                  </div>
                  <Button 
                    size="sm" 
                    className="w-full mt-3"
                    onClick={() => navigate(`/app/station/${station.id}`)}
                  >
                    View Details
                  </Button>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>

        {/* My Location Button */}
        <Button
          size="icon"
          className="absolute bottom-24 right-4 z-[1000] w-12 h-12 rounded-full bg-white shadow-lg text-slate-700 hover:bg-slate-50"
          onClick={() => {
            navigator.geolocation?.getCurrentPosition(
              (pos) => setUserLocation({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
              () => {}
            );
          }}
          data-testid="my-location-btn"
        >
          <Navigation className="w-5 h-5" />
        </Button>
      </div>

      {/* Selected Station Bottom Sheet */}
      {selectedStation && (
        <div className="absolute bottom-20 left-4 right-4 z-[1000] bg-white rounded-2xl shadow-xl p-4 animate-slide-up">
          <button 
            className="absolute top-2 right-2 p-2 text-slate-400 hover:text-slate-600"
            onClick={() => setSelectedStation(null)}
          >
            <X className="w-5 h-5" />
          </button>
          <div className="flex gap-4">
            <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-indigo-100 to-violet-100 flex items-center justify-center flex-shrink-0">
              <Zap className="w-8 h-8 text-indigo-500" />
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-slate-900">{selectedStation.name}</h3>
              <p className="text-sm text-slate-500">{selectedStation.location?.city}</p>
              <div className="flex gap-2 mt-2">
                <Badge variant="outline" className="bg-emerald-50 text-emerald-700 border-emerald-200">
                  {selectedStation.connectors?.filter(c => c.status === 'available').length} available
                </Badge>
                {selectedStation.distance_km && (
                  <span className="text-sm text-slate-500">{selectedStation.distance_km.toFixed(1)} km</span>
                )}
              </div>
            </div>
          </div>
          <Button 
            className="w-full mt-4 bg-indigo-600 hover:bg-indigo-700"
            onClick={() => navigate(`/app/station/${selectedStation.id}`)}
            data-testid="view-station-btn"
          >
            View Station
          </Button>
        </div>
      )}

      {/* Bottom Navigation */}
      <div className="mobile-nav">
        <div className="flex justify-around">
          <Link to="/app" className="mobile-nav-item">
            <Home className="w-6 h-6" />
            <span className="text-xs">Home</span>
          </Link>
          <Link to="/app/map" className="mobile-nav-item active">
            <Map className="w-6 h-6" />
            <span className="text-xs">Map</span>
          </Link>
          <Link to="/app/profile" className="mobile-nav-item">
            <User className="w-6 h-6" />
            <span className="text-xs">Profile</span>
          </Link>
        </div>
      </div>
    </div>
  );
};

export default StationMap;

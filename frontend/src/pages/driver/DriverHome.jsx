import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { 
  Search, MapPin, Zap, Filter, Clock, Star, 
  ChevronRight, Navigation, Wifi, Coffee, Car,
  Home, Map, User, Battery
} from 'lucide-react';

const DriverHome = () => {
  const [stations, setStations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [userLocation, setUserLocation] = useState(null);
  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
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
          // Default to Casablanca if location denied
          setUserLocation({ lat: 33.5715, lng: -7.6471 });
        }
      );
    }
  }, []);

  useEffect(() => {
    fetchStations();
  }, [userLocation]);

  const fetchStations = async () => {
    try {
      const params = new URLSearchParams();
      if (userLocation) {
        params.append('lat', userLocation.lat);
        params.append('lng', userLocation.lng);
        params.append('radius', '50');
      }
      
      const response = await apiClient.get(`/stations?${params.toString()}`);
      setStations(response.data);
    } catch (error) {
      console.error('Error fetching stations:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'available': return 'bg-emerald-100 text-emerald-700 border-emerald-200';
      case 'charging': return 'bg-blue-100 text-blue-700 border-blue-200';
      case 'busy': return 'bg-amber-100 text-amber-700 border-amber-200';
      case 'offline': return 'bg-red-100 text-red-700 border-red-200';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  };

  const getAvailableConnectors = (station) => {
    return station.connectors?.filter(c => c.status === 'available').length || 0;
  };

  const getAmenityIcon = (amenity) => {
    switch (amenity.toLowerCase()) {
      case 'wifi': return <Wifi className="w-4 h-4" />;
      case 'coffee': case 'restaurant': return <Coffee className="w-4 h-4" />;
      case 'parking': return <Car className="w-4 h-4" />;
      default: return null;
    }
  };

  const filteredStations = stations.filter(station =>
    station.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    station.location?.city?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-slate-50 pb-20">
      {/* Header */}
      <div className="bg-gradient-to-r from-indigo-600 to-violet-600 text-white">
        <div className="px-4 pt-12 pb-8">
          <div className="flex items-center justify-between mb-6">
            <div>
              <p className="text-indigo-200 text-sm">Welcome back,</p>
              <h1 className="text-2xl font-heading font-bold">{user?.full_name || 'Driver'}</h1>
            </div>
            <Link to="/app/profile">
              <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center">
                <User className="w-6 h-6" />
              </div>
            </Link>
          </div>

          {/* Search Bar */}
          <div className="relative">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <Input
              placeholder="Search stations, cities..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-12 pr-4 h-12 bg-white text-slate-900 border-0 rounded-xl shadow-lg"
              data-testid="search-input"
            />
          </div>
        </div>

        {/* Quick Stats */}
        <div className="px-4 pb-6">
          <div className="flex gap-3">
            <div className="flex-1 bg-white/10 backdrop-blur rounded-xl p-4">
              <div className="flex items-center gap-2 mb-1">
                <Zap className="w-4 h-4 text-yellow-300" />
                <span className="text-xs text-indigo-200">Available</span>
              </div>
              <p className="text-2xl font-bold">
                {stations.reduce((acc, s) => acc + getAvailableConnectors(s), 0)}
              </p>
              <p className="text-xs text-indigo-200">connectors nearby</p>
            </div>
            <div className="flex-1 bg-white/10 backdrop-blur rounded-xl p-4">
              <div className="flex items-center gap-2 mb-1">
                <MapPin className="w-4 h-4 text-yellow-300" />
                <span className="text-xs text-indigo-200">Stations</span>
              </div>
              <p className="text-2xl font-bold">{stations.length}</p>
              <p className="text-xs text-indigo-200">in your area</p>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="px-4 -mt-4 relative z-10">
        <div className="bg-white rounded-2xl shadow-lg p-4 flex gap-3">
          <Button 
            variant="outline" 
            className="flex-1 h-auto py-3 flex flex-col items-center gap-1 border-slate-200"
            onClick={() => navigate('/app/map')}
            data-testid="quick-map-btn"
          >
            <Map className="w-5 h-5 text-indigo-600" />
            <span className="text-xs">View Map</span>
          </Button>
          <Button 
            variant="outline" 
            className="flex-1 h-auto py-3 flex flex-col items-center gap-1 border-slate-200"
            onClick={() => navigate('/app/map?filter=true')}
            data-testid="quick-filter-btn"
          >
            <Filter className="w-5 h-5 text-indigo-600" />
            <span className="text-xs">Filters</span>
          </Button>
          <Button 
            variant="outline" 
            className="flex-1 h-auto py-3 flex flex-col items-center gap-1 border-slate-200"
            data-testid="quick-nearby-btn"
          >
            <Navigation className="w-5 h-5 text-indigo-600" />
            <span className="text-xs">Nearby</span>
          </Button>
        </div>
      </div>

      {/* Stations List */}
      <div className="px-4 mt-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-heading font-semibold text-slate-900">Nearby Stations</h2>
          <Link to="/app/map" className="text-sm text-indigo-600 font-medium flex items-center gap-1">
            View all <ChevronRight className="w-4 h-4" />
          </Link>
        </div>

        {loading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <Card key={i} className="animate-pulse">
                <CardContent className="p-4">
                  <div className="h-20 bg-slate-200 rounded-lg"></div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <div className="space-y-3">
            {filteredStations.slice(0, 10).map((station, index) => (
              <Card 
                key={station.id} 
                className="station-card cursor-pointer station-enter"
                style={{ animationDelay: `${index * 50}ms` }}
                onClick={() => navigate(`/app/station/${station.id}`)}
                data-testid={`station-card-${station.id}`}
              >
                <CardContent className="p-4">
                  <div className="flex gap-4">
                    {/* Station Image */}
                    <div className="w-20 h-20 rounded-xl bg-gradient-to-br from-indigo-100 to-violet-100 flex items-center justify-center flex-shrink-0 overflow-hidden">
                      {station.images?.[0] ? (
                        <img src={station.images[0]} alt={station.name} className="w-full h-full object-cover" />
                      ) : (
                        <Zap className="w-8 h-8 text-indigo-500" />
                      )}
                    </div>

                    {/* Station Info */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="font-semibold text-slate-900 truncate">{station.name}</h3>
                        {station.distance_km && (
                          <span className="text-sm text-slate-500 flex-shrink-0">
                            {station.distance_km.toFixed(1)} km
                          </span>
                        )}
                      </div>

                      <p className="text-sm text-slate-500 flex items-center gap-1 mt-0.5">
                        <MapPin className="w-3.5 h-3.5" />
                        {station.location?.city || 'Morocco'}
                      </p>

                      {/* Connectors */}
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {station.connectors?.slice(0, 3).map((connector) => (
                          <Badge 
                            key={connector.id}
                            variant="outline"
                            className={`text-xs ${getStatusColor(connector.status)}`}
                          >
                            {connector.connector_type} • {connector.power_kw}kW
                          </Badge>
                        ))}
                      </div>

                      {/* Bottom Row */}
                      <div className="flex items-center justify-between mt-2">
                        <div className="flex items-center gap-2">
                          {station.amenities?.slice(0, 3).map((amenity, i) => (
                            <span key={i} className="text-slate-400">
                              {getAmenityIcon(amenity)}
                            </span>
                          ))}
                        </div>
                        <span className="text-sm font-semibold text-emerald-600">
                          From {Math.min(...station.connectors?.map(c => c.price_per_kwh) || [0]).toFixed(1)} MAD/kWh
                        </span>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Bottom Navigation */}
      <div className="mobile-nav">
        <div className="flex justify-around">
          <Link to="/app" className="mobile-nav-item active" data-testid="nav-home">
            <Home className="w-6 h-6" />
            <span className="text-xs">Home</span>
          </Link>
          <Link to="/app/map" className="mobile-nav-item" data-testid="nav-map">
            <Map className="w-6 h-6" />
            <span className="text-xs">Map</span>
          </Link>
          <Link to="/app/profile" className="mobile-nav-item" data-testid="nav-profile">
            <User className="w-6 h-6" />
            <span className="text-xs">Profile</span>
          </Link>
        </div>
      </div>
    </div>
  );
};

export default DriverHome;

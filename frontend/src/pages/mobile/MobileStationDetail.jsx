import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { apiClient, useAuth } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import {
  Zap, MapPin, ChevronLeft, Navigation, Clock, Star,
  Phone, Globe, Wifi, Coffee, ShoppingBag, Accessibility,
  Battery, Car, CreditCard, Calendar, Share2, Heart
} from 'lucide-react';

const MobileStationDetail = () => {
  const navigate = useNavigate();
  const { stationId } = useParams();
  const { user, isAuthenticated } = useAuth();
  const [station, setStation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedConnector, setSelectedConnector] = useState(null);
  const [isFavorite, setIsFavorite] = useState(false);

  useEffect(() => {
    const fetchStation = async () => {
      try {
        const response = await apiClient.get(`/stations/${stationId}`);
        setStation(response.data);
        if (response.data.connectors?.length > 0) {
          setSelectedConnector(response.data.connectors[0]);
        }
      } catch (error) {
        toast.error('Failed to load station');
        navigate('/app');
      } finally {
        setLoading(false);
      }
    };
    
    if (stationId) {
      fetchStation();
    }
  }, [stationId, navigate]);

  const handleStartCharging = () => {
    if (!isAuthenticated) {
      toast.error('Please login to start charging');
      navigate('/login');
      return;
    }
    
    if (selectedConnector?.status !== 'available') {
      toast.error('This connector is not available');
      return;
    }
    
    navigate(`/app/charging/${stationId}/${selectedConnector.id}`);
  };

  const handleReserve = () => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    navigate(`/app/reserve/${stationId}`);
  };

  const handleNavigate = () => {
    const coords = station.location?.coordinates;
    if (coords) {
      window.open(`https://www.google.com/maps/dir/?api=1&destination=${coords[1]},${coords[0]}`, '_blank');
    }
  };

  const handleShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: station.name,
          text: `Check out this EV charging station: ${station.name}`,
          url: window.location.href
        });
      } catch (e) {
        // User cancelled
      }
    } else {
      navigator.clipboard.writeText(window.location.href);
      toast.success('Link copied to clipboard');
    }
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'available': return 'bg-green-500 text-white';
      case 'charging': case 'occupied': return 'bg-blue-500 text-white';
      case 'reserved': return 'bg-yellow-500 text-black';
      case 'offline': case 'unavailable': return 'bg-red-500 text-white';
      default: return 'bg-gray-500 text-white';
    }
  };

  const getAmenityIcon = (amenity) => {
    const icons = {
      'wifi': <Wifi className="w-4 h-4" />,
      'restroom': <Accessibility className="w-4 h-4" />,
      'cafe': <Coffee className="w-4 h-4" />,
      'shop': <ShoppingBag className="w-4 h-4" />,
      'parking': <Car className="w-4 h-4" />
    };
    return icons[amenity.toLowerCase()] || <Star className="w-4 h-4" />;
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-b-2 border-violet-500"></div>
      </div>
    );
  }

  if (!station) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <p className="text-white">Station not found</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900 pb-24" data-testid="mobile-station-detail">
      {/* Header */}
      <header className="bg-slate-800 px-4 pt-12 pb-4 sticky top-0 z-10">
        <div className="flex items-center justify-between">
          <button 
            onClick={() => navigate(-1)}
            className="p-2 -ml-2"
          >
            <ChevronLeft className="w-6 h-6 text-white" />
          </button>
          <div className="flex gap-2">
            <button 
              onClick={() => setIsFavorite(!isFavorite)}
              className="p-2"
            >
              <Heart className={`w-6 h-6 ${isFavorite ? 'text-red-500 fill-red-500' : 'text-white'}`} />
            </button>
            <button onClick={handleShare} className="p-2">
              <Share2 className="w-6 h-6 text-white" />
            </button>
          </div>
        </div>
      </header>

      <main className="px-4 space-y-6">
        {/* Station Info */}
        <section>
          <h1 className="text-2xl font-bold text-white mb-2">{station.name}</h1>
          <p className="text-slate-400 flex items-center gap-2 mb-3">
            <MapPin className="w-4 h-4" />
            {station.address}, {station.city}
          </p>
          <div className="flex items-center gap-4 text-sm">
            <span className="text-slate-400 flex items-center gap-1">
              <Clock className="w-4 h-4" />
              {station.opening_hours || '24/7'}
            </span>
            <span className="text-slate-400 flex items-center gap-1">
              <Star className="w-4 h-4 text-yellow-500" />
              4.5 (120 reviews)
            </span>
          </div>
        </section>

        {/* Quick Actions */}
        <div className="flex gap-3">
          <Button 
            onClick={handleNavigate}
            className="flex-1 bg-slate-700 hover:bg-slate-600 text-white"
          >
            <Navigation className="w-4 h-4 mr-2" />
            Navigate
          </Button>
          <Button 
            onClick={handleReserve}
            variant="outline"
            className="flex-1 border-violet-500 text-violet-400"
          >
            <Calendar className="w-4 h-4 mr-2" />
            Reserve
          </Button>
        </div>

        {/* Connectors */}
        <section>
          <h2 className="text-lg font-bold text-white mb-3">Connectors</h2>
          <div className="space-y-3">
            {station.connectors?.map((connector, idx) => (
              <Card 
                key={connector.id || idx}
                className={`bg-slate-800 border-2 transition-colors cursor-pointer ${
                  selectedConnector?.id === connector.id 
                    ? 'border-violet-500' 
                    : 'border-slate-700'
                }`}
                onClick={() => setSelectedConnector(connector)}
              >
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 bg-slate-700 rounded-lg flex items-center justify-center">
                        <Battery className="w-6 h-6 text-violet-400" />
                      </div>
                      <div>
                        <p className="text-white font-medium">{connector.connector_type}</p>
                        <p className="text-slate-400 text-sm">{connector.power_kw} kW</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <Badge className={getStatusColor(connector.status)}>
                        {connector.status || 'Unknown'}
                      </Badge>
                      <p className="text-violet-400 font-bold mt-1">
                        {station.pricing?.price_per_kwh || 2.5} MAD/kWh
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* Pricing Info */}
        <section>
          <h2 className="text-lg font-bold text-white mb-3">Pricing</h2>
          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="p-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-slate-400 text-sm">Energy</p>
                  <p className="text-white font-bold">{station.pricing?.price_per_kwh || 2.5} MAD/kWh</p>
                </div>
                <div>
                  <p className="text-slate-400 text-sm">Parking (if applicable)</p>
                  <p className="text-white font-bold">Free</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </section>

        {/* Amenities */}
        {station.amenities?.length > 0 && (
          <section>
            <h2 className="text-lg font-bold text-white mb-3">Amenities</h2>
            <div className="flex flex-wrap gap-2">
              {station.amenities.map((amenity, idx) => (
                <Badge key={idx} variant="outline" className="text-slate-300 border-slate-600 py-2">
                  {getAmenityIcon(amenity)}
                  <span className="ml-2 capitalize">{amenity}</span>
                </Badge>
              ))}
            </div>
          </section>
        )}

        {/* Operator Info */}
        <section>
          <h2 className="text-lg font-bold text-white mb-3">Operator</h2>
          <Card className="bg-slate-800 border-slate-700">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 bg-violet-600 rounded-lg flex items-center justify-center">
                  <Zap className="w-6 h-6 text-white" />
                </div>
                <div>
                  <p className="text-white font-medium">{station.operator_name || 'WATTSC'}</p>
                  <p className="text-slate-400 text-sm">Charging Network</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </section>
      </main>

      {/* Bottom Action */}
      <div className="fixed bottom-0 left-0 right-0 bg-slate-800 border-t border-slate-700 p-4 safe-area-inset-bottom">
        <Button 
          onClick={handleStartCharging}
          disabled={selectedConnector?.status !== 'available'}
          className={`w-full py-6 text-lg font-bold ${
            selectedConnector?.status === 'available'
              ? 'bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-700 hover:to-indigo-700'
              : 'bg-slate-700 cursor-not-allowed'
          }`}
          data-testid="start-charging-btn"
        >
          <Zap className="w-5 h-5 mr-2" />
          {selectedConnector?.status === 'available' ? 'Start Charging' : 'Not Available'}
        </Button>
      </div>
    </div>
  );
};

export default MobileStationDetail;

import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { toast } from 'sonner';
import { 
  Zap, Clock, Battery, StopCircle, Receipt, 
  ChevronLeft, TrendingUp
} from 'lucide-react';

const ChargingSession = () => {
  const { sessionId } = useParams();
  const [session, setSession] = useState(null);
  const [station, setStation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [stopping, setStopping] = useState(false);
  const [elapsedTime, setElapsedTime] = useState(0);
  const [energyDelivered, setEnergyDelivered] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    fetchSession();
    const interval = setInterval(fetchSession, 5000); // Poll every 5 seconds
    return () => clearInterval(interval);
  }, [sessionId]);

  useEffect(() => {
    if (session?.start_time && session?.status === 'charging') {
      const startTime = new Date(session.start_time);
      const updateTimer = () => {
        const now = new Date();
        const elapsed = Math.floor((now - startTime) / 1000);
        setElapsedTime(elapsed);
        
        // Simulate energy delivery (in production this comes from OCPP)
        const connector = station?.connectors?.find(c => c.id === session.connector_id);
        if (connector) {
          const hours = elapsed / 3600;
          const energy = hours * connector.power_kw * 0.8; // 80% efficiency
          setEnergyDelivered(energy);
        }
      };
      
      updateTimer();
      const timer = setInterval(updateTimer, 1000);
      return () => clearInterval(timer);
    }
  }, [session, station]);

  const fetchSession = async () => {
    try {
      const response = await apiClient.get(`/sessions/${sessionId}`);
      setSession(response.data);
      
      if (response.data.station_id) {
        const stationRes = await apiClient.get(`/stations/${response.data.station_id}`);
        setStation(stationRes.data);
      }
    } catch (error) {
      toast.error('Failed to load session');
      navigate('/app');
    } finally {
      setLoading(false);
    }
  };

  const handleStopCharging = async () => {
    setStopping(true);
    try {
      await apiClient.post(`/sessions/${sessionId}/stop`);
      toast.success('Charging session completed!');
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to stop charging');
    } finally {
      setStopping(false);
    }
  };

  const formatTime = (seconds) => {
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const connector = station?.connectors?.find(c => c.id === session?.connector_id);
  const currentCost = connector ? (energyDelivered * connector.price_per_kwh).toFixed(2) : 0;

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  const isActive = session?.status === 'charging' || session?.status === 'authorized';
  const isCompleted = session?.status === 'completed';

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-600 to-violet-700 text-white">
      {/* Header */}
      <div className="px-4 pt-6 pb-4">
        <button 
          onClick={() => navigate('/app')}
          className="w-10 h-10 rounded-full bg-white/20 backdrop-blur flex items-center justify-center"
        >
          <ChevronLeft className="w-6 h-6" />
        </button>
      </div>

      {/* Main Content */}
      <div className="px-4 text-center">
        {/* Status Indicator */}
        <div className="mb-6">
          {isActive && (
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-white/20 backdrop-blur rounded-full">
              <div className="w-3 h-3 rounded-full bg-emerald-400 animate-pulse"></div>
              <span className="text-sm font-medium">Charging in Progress</span>
            </div>
          )}
          {isCompleted && (
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-emerald-500/20 backdrop-blur rounded-full">
              <div className="w-3 h-3 rounded-full bg-emerald-400"></div>
              <span className="text-sm font-medium">Session Completed</span>
            </div>
          )}
        </div>

        {/* Energy Counter */}
        <div className="mb-8">
          <div className="text-6xl font-bold font-mono mb-2" data-testid="energy-counter">
            {isCompleted ? session.energy_delivered_kwh?.toFixed(2) : energyDelivered.toFixed(2)}
          </div>
          <p className="text-indigo-200">kWh delivered</p>
        </div>

        {/* Progress Ring */}
        <div className="relative w-48 h-48 mx-auto mb-8">
          <svg className="w-full h-full transform -rotate-90">
            <circle
              cx="96"
              cy="96"
              r="88"
              stroke="rgba(255,255,255,0.2)"
              strokeWidth="8"
              fill="none"
            />
            <circle
              cx="96"
              cy="96"
              r="88"
              stroke="url(#gradient)"
              strokeWidth="8"
              fill="none"
              strokeLinecap="round"
              strokeDasharray={553}
              strokeDashoffset={isActive ? 553 - (Math.min(energyDelivered / 50, 1) * 553) : 0}
              className="transition-all duration-1000"
            />
            <defs>
              <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#10B981" />
                <stop offset="100%" stopColor="#34D399" />
              </linearGradient>
            </defs>
          </svg>
          
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            {isActive && (
              <>
                <Battery className="w-8 h-8 text-emerald-400 mb-2 charging-pulse" />
                <span className="text-2xl font-bold font-mono" data-testid="session-timer">
                  {formatTime(elapsedTime)}
                </span>
              </>
            )}
            {isCompleted && (
              <>
                <Zap className="w-12 h-12 text-emerald-400 mb-2" />
                <span className="text-lg">Complete</span>
              </>
            )}
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-2 gap-4 mb-8">
          <Card className="bg-white/10 backdrop-blur border-0">
            <CardContent className="p-4 text-center">
              <TrendingUp className="w-6 h-6 mx-auto mb-2 text-emerald-400" />
              <p className="text-2xl font-bold">
                {isCompleted ? session.total_amount?.toFixed(2) : currentCost}
              </p>
              <p className="text-xs text-indigo-200">MAD Total</p>
            </CardContent>
          </Card>
          
          <Card className="bg-white/10 backdrop-blur border-0">
            <CardContent className="p-4 text-center">
              <Zap className="w-6 h-6 mx-auto mb-2 text-yellow-400" />
              <p className="text-2xl font-bold">{connector?.power_kw || 0}</p>
              <p className="text-xs text-indigo-200">kW Power</p>
            </CardContent>
          </Card>
        </div>

        {/* Station Info */}
        <Card className="bg-white/10 backdrop-blur border-0 mb-6">
          <CardContent className="p-4">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-white/20 flex items-center justify-center">
                <Zap className="w-6 h-6" />
              </div>
              <div className="text-left">
                <p className="font-semibold">{station?.name}</p>
                <p className="text-sm text-indigo-200">
                  {connector?.connector_type} • {connector?.price_per_kwh} MAD/kWh
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Actions */}
        {isActive && (
          <Button 
            className="w-full h-14 bg-red-500 hover:bg-red-600 text-white font-semibold text-lg rounded-2xl"
            onClick={handleStopCharging}
            disabled={stopping}
            data-testid="stop-charging-btn"
          >
            {stopping ? (
              <span className="flex items-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Stopping...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <StopCircle className="w-6 h-6" />
                Stop Charging
              </span>
            )}
          </Button>
        )}

        {isCompleted && (
          <div className="space-y-3">
            <Card className="bg-white text-slate-900">
              <CardContent className="p-4">
                <h3 className="font-semibold mb-3 flex items-center gap-2">
                  <Receipt className="w-5 h-5" />
                  Session Summary
                </h3>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Energy</span>
                    <span className="font-medium">{session.energy_delivered_kwh?.toFixed(2)} kWh</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Duration</span>
                    <span className="font-medium">
                      {session.start_time && session.end_time ? 
                        formatTime(Math.floor((new Date(session.end_time) - new Date(session.start_time)) / 1000)) : 
                        '--:--:--'}
                    </span>
                  </div>
                  <div className="flex justify-between border-t pt-2">
                    <span className="font-semibold">Total</span>
                    <span className="font-bold text-indigo-600">{session.total_amount?.toFixed(2)} MAD</span>
                  </div>
                </div>
              </CardContent>
            </Card>
            
            <Button 
              className="w-full h-12 bg-white text-indigo-600 hover:bg-indigo-50 font-semibold rounded-2xl"
              onClick={() => navigate('/app')}
              data-testid="back-home-btn"
            >
              Back to Home
            </Button>
          </div>
        )}
      </div>
    </div>
  );
};

export default ChargingSession;

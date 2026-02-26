import React, { useState, useEffect, useCallback } from 'react';
import { apiClient, useAuth } from '../../App';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { toast } from 'sonner';
import {
  Zap, Server, Activity, RefreshCw, Power, Wifi, WifiOff,
  Play, Square, RotateCcw, Unlock, ChevronRight, AlertTriangle,
  CheckCircle, Clock, Settings
} from 'lucide-react';

const OCPPDashboard = () => {
  const { user, logout } = useAuth();
  const [ocppStatus, setOcppStatus] = useState(null);
  const [stations, setStations] = useState([]);
  const [dashboardStats, setDashboardStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedStation, setSelectedStation] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      const [statusRes, stationsRes, statsRes] = await Promise.all([
        apiClient.get('/citrineos/status'),
        apiClient.get('/citrineos/stations'),
        apiClient.get('/citrineos/dashboard/stats')
      ]);
      
      setOcppStatus(statusRes.data);
      setStations(stationsRes.data);
      setDashboardStats(statsRes.data);
    } catch (error) {
      console.error('Failed to fetch OCPP data:', error);
      toast.error('Failed to load OCPP data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    // Refresh every 10 seconds
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  const handleRemoteStart = async (stationId) => {
    try {
      const response = await apiClient.post(`/citrineos/stations/${stationId}/start`, {
        id_token: user.id,
        evse_id: 1,
        connector_id: 1
      });
      
      if (response.data.success) {
        toast.success('Remote start command sent');
      } else {
        toast.error(response.data.message);
      }
    } catch (error) {
      toast.error('Failed to send remote start');
    }
  };

  const handleRemoteStop = async (stationId, transactionId) => {
    try {
      const response = await apiClient.post(`/citrineos/stations/${stationId}/stop`, {
        transaction_id: transactionId || 'test-transaction'
      });
      
      if (response.data.success) {
        toast.success('Remote stop command sent');
      } else {
        toast.error(response.data.message);
      }
    } catch (error) {
      toast.error('Failed to send remote stop');
    }
  };

  const handleReset = async (stationId, resetType = 'Immediate') => {
    try {
      const response = await apiClient.post(`/citrineos/stations/${stationId}/reset`, {
        reset_type: resetType
      });
      
      if (response.data.success) {
        toast.success(`Reset command sent (${resetType})`);
      } else {
        toast.error(response.data.message);
      }
    } catch (error) {
      toast.error('Failed to send reset');
    }
  };

  const handleUnlock = async (stationId, evseId, connectorId) => {
    try {
      const response = await apiClient.post(`/citrineos/stations/${stationId}/unlock`, {
        evse_id: evseId,
        connector_id: connectorId
      });
      
      if (response.data.success) {
        toast.success('Unlock command sent');
      } else {
        toast.error(response.data.message);
      }
    } catch (error) {
      toast.error('Failed to send unlock');
    }
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'available': return 'bg-green-500';
      case 'occupied': case 'charging': return 'bg-blue-500';
      case 'reserved': return 'bg-yellow-500';
      case 'unavailable': return 'bg-gray-500';
      case 'faulted': return 'bg-red-500';
      case 'online': return 'bg-green-500';
      case 'offline': return 'bg-red-500';
      default: return 'bg-gray-400';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-violet-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Header */}
      <header className="bg-slate-800 border-b border-slate-700 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="bg-violet-600 p-2 rounded-lg">
                <Server className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">CitrineOS OCPP</h1>
                <p className="text-xs text-slate-400">OCPP 2.0.1 Management</p>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <Badge variant={ocppStatus?.status === 'running' ? 'success' : 'destructive'} className="gap-1">
                {ocppStatus?.status === 'running' ? (
                  <><CheckCircle className="h-3 w-3" /> Server Online</>
                ) : (
                  <><AlertTriangle className="h-3 w-3" /> Server Offline</>
                )}
              </Badge>
              <Button variant="ghost" size="icon" onClick={fetchData} data-testid="refresh-btn">
                <RefreshCw className="h-5 w-5 text-slate-400" />
              </Button>
              <Button variant="ghost" onClick={() => window.location.href = '/backoffice/dashboard'}>
                Back to Dashboard
              </Button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Server Status Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="bg-slate-800 border-slate-700" data-testid="ocpp-status-card">
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="bg-violet-600/20 p-3 rounded-lg">
                  <Server className="h-6 w-6 text-violet-400" />
                </div>
                <div>
                  <p className="text-sm text-slate-400">OCPP Server</p>
                  <p className="text-2xl font-bold text-white capitalize">{ocppStatus?.status || 'Unknown'}</p>
                  <p className="text-xs text-slate-500">v{ocppStatus?.ocpp_version}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700" data-testid="connected-stations-card">
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="bg-green-600/20 p-3 rounded-lg">
                  <Wifi className="h-6 w-6 text-green-400" />
                </div>
                <div>
                  <p className="text-sm text-slate-400">Connected</p>
                  <p className="text-2xl font-bold text-white">{dashboardStats?.online_stations || 0}</p>
                  <p className="text-xs text-slate-500">Charging stations</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700" data-testid="offline-stations-card">
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="bg-red-600/20 p-3 rounded-lg">
                  <WifiOff className="h-6 w-6 text-red-400" />
                </div>
                <div>
                  <p className="text-sm text-slate-400">Offline</p>
                  <p className="text-2xl font-bold text-white">{dashboardStats?.offline_stations || 0}</p>
                  <p className="text-xs text-slate-500">Charging stations</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-800 border-slate-700" data-testid="connectors-card">
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="bg-blue-600/20 p-3 rounded-lg">
                  <Zap className="h-6 w-6 text-blue-400" />
                </div>
                <div>
                  <p className="text-sm text-slate-400">Connectors</p>
                  <p className="text-2xl font-bold text-white">{dashboardStats?.total_connectors || 0}</p>
                  <p className="text-xs text-slate-500">OCPP managed</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Connector Status Breakdown */}
        {dashboardStats?.connector_status && Object.keys(dashboardStats.connector_status).some(k => dashboardStats.connector_status[k] > 0) && (
          <Card className="bg-slate-800 border-slate-700 mb-8" data-testid="connector-status-breakdown">
            <CardHeader>
              <CardTitle className="text-white text-lg">Connector Status</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex gap-4 flex-wrap">
                {Object.entries(dashboardStats.connector_status).map(([status, count]) => (
                  <div key={status} className="flex items-center gap-2">
                    <div className={`w-3 h-3 rounded-full ${getStatusColor(status)}`}></div>
                    <span className="text-slate-300">{status}: {count}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Connected Stations */}
        <Card className="bg-slate-800 border-slate-700" data-testid="stations-list-card">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-white text-lg">Connected Charging Stations</CardTitle>
                <CardDescription className="text-slate-400">
                  Real-time OCPP 2.0.1 connected chargers
                </CardDescription>
              </div>
              <Badge variant="outline" className="text-slate-400 border-slate-600">
                {stations.length} stations
              </Badge>
            </div>
          </CardHeader>
          <CardContent>
            {stations.length === 0 ? (
              <div className="text-center py-12">
                <Server className="h-16 w-16 text-slate-600 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-white mb-2">No Chargers Connected</h3>
                <p className="text-slate-400 mb-4">
                  Connect your OCPP 2.0.1 compatible chargers to this server
                </p>
                <div className="bg-slate-700/50 rounded-lg p-4 max-w-md mx-auto">
                  <p className="text-sm text-slate-300 mb-2">WebSocket Endpoint:</p>
                  <code className="text-violet-400 text-sm bg-slate-800 px-2 py-1 rounded">
                    ws://your-server:9000/ocpp/CHARGER_ID
                  </code>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {stations.map((station) => (
                  <div
                    key={station.station_id}
                    className="bg-slate-700/50 rounded-lg p-4 border border-slate-600 hover:border-violet-500/50 transition-colors"
                    data-testid={`station-${station.station_id}`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className={`w-3 h-3 rounded-full ${station.is_connected ? 'bg-green-500' : 'bg-red-500'}`}></div>
                        <div>
                          <h4 className="font-medium text-white">{station.station_id}</h4>
                          <p className="text-sm text-slate-400">
                            {station.vendor} {station.model}
                            {station.serial_number && ` • SN: ${station.serial_number}`}
                          </p>
                          <div className="flex items-center gap-2 mt-1">
                            <Clock className="h-3 w-3 text-slate-500" />
                            <span className="text-xs text-slate-500">
                              Last heartbeat: {station.last_heartbeat ? new Date(station.last_heartbeat).toLocaleString() : 'Never'}
                            </span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-2">
                        <Badge className={getStatusColor(station.status)}>
                          {station.status}
                        </Badge>
                        
                        {station.is_connected && (
                          <div className="flex gap-1">
                            <Button
                              size="sm"
                              variant="outline"
                              className="border-green-600 text-green-400 hover:bg-green-600/20"
                              onClick={() => handleRemoteStart(station.station_id)}
                              data-testid={`start-btn-${station.station_id}`}
                            >
                              <Play className="h-4 w-4" />
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="border-red-600 text-red-400 hover:bg-red-600/20"
                              onClick={() => handleRemoteStop(station.station_id)}
                              data-testid={`stop-btn-${station.station_id}`}
                            >
                              <Square className="h-4 w-4" />
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="border-yellow-600 text-yellow-400 hover:bg-yellow-600/20"
                              onClick={() => handleReset(station.station_id)}
                              data-testid={`reset-btn-${station.station_id}`}
                            >
                              <RotateCcw className="h-4 w-4" />
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              className="border-blue-600 text-blue-400 hover:bg-blue-600/20"
                              onClick={() => handleUnlock(station.station_id, 1, 1)}
                              data-testid={`unlock-btn-${station.station_id}`}
                            >
                              <Unlock className="h-4 w-4" />
                            </Button>
                          </div>
                        )}
                      </div>
                    </div>
                    
                    {/* Connectors */}
                    {Object.keys(station.connectors || {}).length > 0 && (
                      <div className="mt-4 pt-4 border-t border-slate-600">
                        <p className="text-sm text-slate-400 mb-2">Connectors:</p>
                        <div className="flex gap-2 flex-wrap">
                          {Object.entries(station.connectors).map(([id, status]) => (
                            <Badge key={id} variant="outline" className={`${getStatusColor(status)} bg-opacity-20`}>
                              Connector {id}: {status}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Instructions Card */}
        <Card className="bg-slate-800 border-slate-700 mt-8" data-testid="instructions-card">
          <CardHeader>
            <CardTitle className="text-white text-lg flex items-center gap-2">
              <Settings className="h-5 w-5" />
              Integration Guide
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-6">
              <div>
                <h4 className="text-white font-medium mb-2">WebSocket Connection</h4>
                <p className="text-slate-400 text-sm mb-2">
                  Configure your OCPP 2.0.1 charger to connect to:
                </p>
                <code className="block bg-slate-700 text-violet-400 p-2 rounded text-sm">
                  ws://your-server:9000/ocpp/YOUR_CHARGER_ID
                </code>
              </div>
              <div>
                <h4 className="text-white font-medium mb-2">Supported OCPP Messages</h4>
                <ul className="text-slate-400 text-sm space-y-1">
                  <li>• BootNotification</li>
                  <li>• Heartbeat</li>
                  <li>• StatusNotification</li>
                  <li>• TransactionEvent (Start/Stop/Update)</li>
                  <li>• MeterValues</li>
                  <li>• Remote Start/Stop Transaction</li>
                </ul>
              </div>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
};

export default OCPPDashboard;

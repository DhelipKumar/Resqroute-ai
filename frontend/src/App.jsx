import React, { useState } from 'react';
import Sidebar from './components/layout/Sidebar';
import Header from './components/layout/Header';
import DashboardView from './components/views/DashboardView';
import EmergencyRoutingView from './components/views/EmergencyRoutingView';
import LiveTrafficView from './components/views/LiveTrafficView';
import RouteComparisonView from './components/views/RouteComparisonView';
import SimulationView from './components/views/SimulationView';
import MLPerformanceView from './components/views/MLPerformanceView';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');

  const tabLabels = {
    dashboard: 'Dashboard',
    routing: 'Emergency Routing',
    traffic: 'Live Traffic',
    comparison: 'Route Comparison',
    simulation: 'Simulation',
    ml: 'ML Performance',
  };

  const renderActiveView = () => {
    switch (activeTab) {
      case 'dashboard':
        return <DashboardView />;
      case 'routing':
        return <EmergencyRoutingView />;
      case 'traffic':
        return <LiveTrafficView />;
      case 'comparison':
        return <RouteComparisonView />;
      case 'simulation':
        return <SimulationView />;
      case 'ml':
        return <MLPerformanceView />;
      default:
        return <DashboardView />;
    }
  };

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100 font-sans antialiased overflow-x-hidden">
      {/* Sidebar Navigation */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header activeTabLabel={tabLabels[activeTab]} />
        <main className="flex-1 p-8 space-y-8 overflow-y-auto">
          {renderActiveView()}
        </main>
      </div>
    </div>
  );
}

import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import LoginPage from './pages/LoginPage';
import QueueExplorer from './pages/QueueExplorer';
import JobDetail from './pages/JobDetail';
import WorkerMonitor from './pages/WorkerMonitor';
import QueueConfig from './pages/QueueConfig';
import DLQView from './pages/DLQView';
import MetricsDashboard from './pages/MetricsDashboard';
import ScheduledJobsPage from './pages/ScheduledJobsPage';
import { useAuth } from './hooks/useAuth';
import { OrgProvider } from './context/OrgContext';

const ProtectedRoute = ({ children }) => {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  
  return (
    <OrgProvider>
      <div className="app-container">
        <Sidebar />
        <main className="main-content">
          <div className="page-wrapper">
            {children}
          </div>
        </main>
      </div>
    </OrgProvider>
  );
};

const App = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        
        {/* Protected Routes */}
        <Route path="/" element={<ProtectedRoute><QueueExplorer /></ProtectedRoute>} />
        <Route path="/queues" element={<ProtectedRoute><QueueExplorer /></ProtectedRoute>} />
        <Route path="/queues/:queueId/jobs/:jobId" element={<ProtectedRoute><JobDetail /></ProtectedRoute>} />
        <Route path="/queues/:queueId/config" element={<ProtectedRoute><QueueConfig /></ProtectedRoute>} />
        <Route path="/workers" element={<ProtectedRoute><WorkerMonitor /></ProtectedRoute>} />
        <Route path="/dlq" element={<ProtectedRoute><DLQView /></ProtectedRoute>} />
        <Route path="/metrics" element={<ProtectedRoute><MetricsDashboard /></ProtectedRoute>} />
        <Route path="/scheduled-jobs" element={<ProtectedRoute><ScheduledJobsPage /></ProtectedRoute>} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;

import React, { createContext, useContext, useState, useEffect } from 'react';
import apiClient from '../api/client';
import { useAuth } from '../hooks/useAuth';

const OrgContext = createContext(null);

export const OrgProvider = ({ children }) => {
  const { isAuthenticated } = useAuth();
  const [activeOrg, setActiveOrg] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchOrgs = async () => {
      if (!isAuthenticated) {
        setLoading(false);
        return;
      }
      try {
        const res = await apiClient.get('/organizations');
        if (Array.isArray(res.data)) {
          setOrganizations(res.data);
          if (res.data.length > 0) {
            setActiveOrg(res.data[0]);
          }
        }
      } catch (e) {
        console.error('Failed to fetch orgs', e);
      } finally {
        setLoading(false);
      }
    };
    
    fetchOrgs();
  }, [isAuthenticated]);

  return (
    <OrgContext.Provider value={{ activeOrg, organizations, loading, setActiveOrg }}>
      {children}
    </OrgContext.Provider>
  );
};

export const useOrg = () => {
  const context = useContext(OrgContext);
  if (!context) {
    throw new Error('useOrg must be used within an OrgProvider');
  }
  return context;
};

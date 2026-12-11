import React from 'react';
import { createBrowserRouter, Navigate } from 'react-router-dom';
import { AppLayout } from '../components/layout/AppLayout';
import { LoginPage } from '../pages/auth/LoginPage';
import { DashboardPage } from '../pages/dashboard/DashboardPage';
import { AuraPage } from '../pages/aura/AuraPage';
import { CheckInPage } from '../pages/check-in/CheckInPage';
import { BodyMapPage } from '../pages/body-map/BodyMapPage';
import { MedicationsPage } from '../pages/medications/MedicationsPage';
import { ReportsPage } from '../pages/reports/ReportsPage';
import { AnalyticsPage } from '../pages/analytics/AnalyticsPage';
import { SmartwatchPage } from '../pages/smartwatch/SmartwatchPage';
import { AppointmentsPage } from '../pages/appointments/AppointmentsPage';
import { EmergencyPage } from '../pages/emergency/EmergencyPage';
import { SettingsPage } from '../pages/settings/SettingsPage';

export const router = createBrowserRouter([
  // Public Auth Routes
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/register',
    element: <LoginPage />,
  },
  {
    path: '/forgot-password',
    element: <LoginPage />,
  },

  // Protected Healthcare Portal Routes
  {
    path: '/',
    element: <AppLayout />,
    children: [
      {
        index: true,
        element: <Navigate to="/dashboard" replace />,
      },
      {
        path: 'dashboard',
        element: <DashboardPage />,
      },
      {
        path: 'aura',
        element: <AuraPage />,
      },
      {
        path: 'check-in',
        element: <CheckInPage />,
      },
      {
        path: 'body-map',
        element: <BodyMapPage />,
      },
      {
        path: 'medications',
        element: <MedicationsPage />,
      },
      {
        path: 'reports',
        element: <ReportsPage />,
      },
      {
        path: 'analytics',
        element: <AnalyticsPage />,
      },
      {
        path: 'smartwatch',
        element: <SmartwatchPage />,
      },
      {
        path: 'appointments',
        element: <AppointmentsPage />,
      },
      {
        path: 'emergency',
        element: <EmergencyPage />,
      },
      {
        path: 'settings',
        element: <SettingsPage />,
      },
    ],
  },
  {
    path: '*',
    element: <Navigate to="/dashboard" replace />,
  },
]);


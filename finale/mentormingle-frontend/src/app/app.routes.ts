import { Routes } from '@angular/router';
import { authGuard } from './guards/auth.guard';

export const routes: Routes = [
  { path: '', redirectTo: '/dashboard', pathMatch: 'full' },
  { 
    path: 'login', 
    loadComponent: () => import('./components/login/login').then(m => m.Login)
  },
  { 
    path: 'register', 
    loadComponent: () => import('./components/register/register').then(m => m.Register)
  },
  { 
    path: 'dashboard', 
    loadComponent: () => import('./components/dashboard/dashboard').then(m => m.Dashboard),
    canActivate: [authGuard]
  },
  { 
    path: 'find-coaches', 
    loadComponent: () => import('./components/find-coaches/find-coaches').then(m => m.FindCoaches),
    canActivate: [authGuard]
  },
  { 
    path: 'sessions', 
    loadComponent: () => import('./components/sessions/sessions').then(m => m.Sessions),
    canActivate: [authGuard]
  },

  { 
    path: 'session-requests', 
    loadComponent: () => import('./components/session-requests/session-requests').then(m => m.SessionRequestsComponent),
    canActivate: [authGuard]
  },
  { 
    path: 'profile', 
    loadComponent: () => import('./components/profile/profile').then(m => m.Profile),
    canActivate: [authGuard]
  },
  { 
    path: 'admin', 
    loadComponent: () => import('./components/admin-dashboard/admin-dashboard').then(m => m.AdminDashboard),
    canActivate: [authGuard]
  },
  { path: '**', redirectTo: '/login' }
];

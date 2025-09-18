import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, of } from 'rxjs';
import { map, catchError } from 'rxjs/operators';
import { AuthService } from '../services/auth';

export const authGuard = (): Observable<boolean> | boolean => {
  const authService = inject(AuthService);
  const router = inject(Router);

  if (!authService.isLoggedIn()) {
    router.navigate(['/login']);
    return false;
  }

  // Check if user data is already loaded
  const currentUser = authService.getCurrentUser();
  if (currentUser) {
    return true; // User data is cached, proceed immediately
  }

  // Load user data if not cached
  return authService.getCurrentUserFromAPI().pipe(
    map(() => true), // User loaded successfully
    catchError(() => {
      // Token invalid, redirect to login
      authService.logout();
      router.navigate(['/login']);
      return of(false);
    })
  );
};
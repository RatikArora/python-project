import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, BehaviorSubject } from 'rxjs';
import { tap } from 'rxjs/operators';

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  phone?: string;
  location?: string;
  bio?: string;
  timezone: string;
  profile_image_url?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  confirm_password: string;
  first_name: string;
  last_name: string;
  role: string;
  phone?: string;
  location?: string;
  bio?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private apiUrl = 'http://localhost:8000';
  private currentUserSubject = new BehaviorSubject<User | null>(null);
  public currentUser$ = this.currentUserSubject.asObservable();
  private isBrowser: boolean;

  constructor(
    private http: HttpClient,
    @Inject(PLATFORM_ID) platformId: Object
  ) {
    this.isBrowser = isPlatformBrowser(platformId);
    
    // Check if user is already logged in (only in browser)
    if (this.isBrowser) {
      const token = this.getToken();
      if (token) {
        this.loadCurrentUser();
      }
    }
  }

  register(userData: RegisterRequest): Observable<any> {
    return this.http.post(`${this.apiUrl}/register`, userData);
  }

  login(credentials: LoginRequest): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${this.apiUrl}/login`, credentials)
      .pipe(
        tap(response => {
          if (response.access_token && this.isBrowser) {
            localStorage.setItem('access_token', response.access_token);
            this.currentUserSubject.next(response.user);
          }
        })
      );
  }

  logout(): void {
    if (this.isBrowser) {
      localStorage.removeItem('access_token');
    }
    this.currentUserSubject.next(null);
  }

  getToken(): string | null {
    if (this.isBrowser) {
      return localStorage.getItem('access_token');
    }
    return null;
  }

  isLoggedIn(): boolean {
    return !!this.getToken();
  }

  getCurrentUser(): User | null {
    return this.currentUserSubject.value;
  }

  getCurrentUserFromAPI(): Observable<User> {
    // If we already have user data, return it immediately
    const currentUser = this.getCurrentUser();
    if (currentUser) {
      return new Observable(observer => {
        observer.next(currentUser);
        observer.complete();
      });
    }

    const headers = this.getAuthHeaders();
    return this.http.get<User>(`${this.apiUrl}/users/me`, { headers })
      .pipe(
        tap(user => {
          // Cache the user data
          this.currentUserSubject.next(user);
        })
      );
  }

  private loadCurrentUser(): void {
    this.getCurrentUserFromAPI().subscribe({
      next: (user) => this.currentUserSubject.next(user),
      error: () => {
        // Token might be expired, logout
        this.logout();
      }
    });
  }

  getAuthHeaders(): HttpHeaders {
    const token = this.getToken();
    return new HttpHeaders({
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    });
  }
}

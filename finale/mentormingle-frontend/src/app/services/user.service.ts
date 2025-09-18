import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthService, User } from './auth';

export interface Coach extends User {
  expertise_areas?: string;
  hourly_rate?: number;
  availability_schedule?: any;
  profile_image_url?: string;
  goals?: string;
  interests?: string;
  experience_level?: string;
  is_verified?: boolean;
  is_active?: boolean;
}

export interface UserProfile {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  phone?: string;
  location?: string;
  bio?: string;
  timezone?: string;
  profile_image_url?: string;
  availability_schedule?: any;
  expertise_areas?: string;
  hourly_rate?: number;
  goals?: string;
  interests?: string;
  experience_level?: string;
  is_active?: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface UpdateProfileRequest {
  first_name?: string;
  last_name?: string;
  phone?: string;
  location?: string;
  bio?: string;
  timezone?: string;
  expertise_areas?: string;
  hourly_rate?: number;
  goals?: string;
  interests?: string;
  experience_level?: string;
  availability_schedule?: any;
}

@Injectable({
  providedIn: 'root'
})
export class UserService {
  private apiUrl = 'http://localhost:8000';

  constructor(
    private http: HttpClient,
    private authService: AuthService
  ) {}

  // Get current user's detailed profile
  getMyProfile(): Observable<UserProfile> {
    return this.http.get<UserProfile>(`${this.apiUrl}/users/me`, {
      headers: this.getAuthHeaders()
    });
  }

  // Update user profile
  updateProfile(profileData: UpdateProfileRequest): Observable<UserProfile> {
    return this.http.put<UserProfile>(`${this.apiUrl}/users/me/profile`, profileData, {
      headers: this.getAuthHeaders()
    });
  }

  // Get all coaches
  getAllCoaches(): Observable<Coach[]> {
    return this.http.get<Coach[]>(`${this.apiUrl}/users/coaches`, {
      headers: this.getAuthHeaders()
    });
  }

  // Get coach availability (coaches only)
  getMyAvailability(): Observable<{ availability_schedule: any; timezone: string }> {
    return this.http.get<{ availability_schedule: any; timezone: string }>(`${this.apiUrl}/users/me/availability`, {
      headers: this.getAuthHeaders()
    });
  }

  // Update availability (coaches only)
  updateAvailability(availability: any): Observable<{ message: string }> {
    return this.http.put<{ message: string }>(`${this.apiUrl}/users/me/availability`, availability, {
      headers: this.getAuthHeaders()
    });
  }

  // Search coaches with filters
  searchCoaches(filters: {
    location?: string;
    expertise?: string;
    min_rating?: number;
    max_rate?: number;
    availability?: string;
  } = {}): Observable<Coach[]> {
    // For now, just return all coaches - could be enhanced with actual filtering endpoint
    return this.getAllCoaches();
  }

  // Upload profile image
  uploadProfileImage(formData: FormData): Observable<{profile_image_url: string}> {
    const token = this.authService.getToken();
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${token}`
      // Don't set Content-Type for FormData, let the browser set it
    });
    
    return this.http.post<{profile_image_url: string}>(`${this.apiUrl}/upload/profile-image`, formData, {
      headers
    });
  }

  // Remove profile image
  removeProfileImage(): Observable<{message: string}> {
    return this.http.delete<{message: string}>(`${this.apiUrl}/upload/profile-image`, {
      headers: this.getAuthHeaders()
    });
  }

  private getAuthHeaders(): HttpHeaders {
    const token = this.authService.getToken();
    return new HttpHeaders({
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    });
  }
}
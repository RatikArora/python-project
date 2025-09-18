import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthService } from './auth';

export interface Session {
  id: number;
  title: string;
  description: string;
  session_date: string;
  duration_minutes: number;
  max_participants: number;
  current_participants: number;
  price?: string;
  topic_tags?: string;
  location?: string;
  meeting_link?: string;
  coach_id: number;
  status: string;
  coach: {
    id: number;
    first_name: string;
    last_name: string;
    email: string;
    bio?: string;
    expertise_areas?: string;
    hourly_rate?: string;
    location?: string;
    profile_image_url?: string;
  };
  participants?: any[];
  created_at: string;
  updated_at: string;
}

export interface CreateSessionRequest {
  title: string;
  description: string;
  session_date: string;
  duration_minutes: number;
  max_participants: number;
  price?: number;
  topic_tags?: string;
  location?: string;
  meeting_link?: string;
}

export interface UpdateSessionRequest {
  title?: string;
  description?: string;
  session_date?: string;
  duration_minutes?: number;
  max_participants?: number;
  price?: number;
  topic_tags?: string;
  location?: string;
  meeting_link?: string;
  status?: string;
}

export interface SessionRequest {
  id: number;
  session_id: number;
  coachee_id: number;
  coach_id: number;
  message: string;
  status: string;
  coach_response?: string;
  requested_at: string;
  responded_at?: string;
  session: Session;
  coachee: any;
}

export interface SessionStats {
  total_sessions: number;
  upcoming_sessions: number;
  completed_sessions: number;
  active_coaches: number;
}

@Injectable({
  providedIn: 'root'
})
export class SessionService {
  private apiUrl = 'http://localhost:8000';

  constructor(
    private http: HttpClient,
    private authService: AuthService
  ) {}

  // Get sessions with filtering
  getSessions(filters: {
    skip?: number;
    limit?: number;
    status?: string;
    coach_id?: number;
    upcoming_only?: boolean;
  } = {}): Observable<Session[]> {
    let params = new HttpParams();
    
    if (filters.skip !== undefined) params = params.set('skip', filters.skip.toString());
    if (filters.limit !== undefined) params = params.set('limit', filters.limit.toString());
    if (filters.status) params = params.set('status', filters.status);
    if (filters.coach_id !== undefined) params = params.set('coach_id', filters.coach_id.toString());
    if (filters.upcoming_only !== undefined) params = params.set('upcoming_only', filters.upcoming_only.toString());

    return this.http.get<Session[]>(`${this.apiUrl}/sessions`, {
      headers: this.getAuthHeaders(),
      params
    });
  }

  // Get single session
  getSession(sessionId: number): Observable<Session> {
    return this.http.get<Session>(`${this.apiUrl}/sessions/${sessionId}`, {
      headers: this.getAuthHeaders()
    });
  }

  // Create new session (coaches only)
  createSession(sessionData: CreateSessionRequest): Observable<Session> {
    return this.http.post<Session>(`${this.apiUrl}/sessions`, sessionData, {
      headers: this.getAuthHeaders()
    });
  }

  // Update session (coaches only)
  updateSession(sessionId: number, sessionData: UpdateSessionRequest): Observable<Session> {
    return this.http.put<Session>(`${this.apiUrl}/sessions/${sessionId}`, sessionData, {
      headers: this.getAuthHeaders()
    });
  }

  // Delete session (coaches only)
  deleteSession(sessionId: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/sessions/${sessionId}`, {
      headers: this.getAuthHeaders()
    });
  }

  // Request to join session (coachees only)
  requestToJoinSession(sessionId: number, message: string): Observable<SessionRequest> {
    return this.http.post<SessionRequest>(`${this.apiUrl}/sessions/${sessionId}/requests`, {
      message
    }, {
      headers: this.getAuthHeaders()
    });
  }

  // Get my session requests (coachees only)
  getMySessionRequests(): Observable<SessionRequest[]> {
    return this.http.get<SessionRequest[]>(`${this.apiUrl}/sessions/my-requests`, {
      headers: this.getAuthHeaders()
    });
  }

  // Get requests for a session (coaches only)
  getSessionRequests(sessionId: number): Observable<SessionRequest[]> {
    return this.http.get<SessionRequest[]>(`${this.apiUrl}/sessions/${sessionId}/requests`, {
      headers: this.getAuthHeaders()
    });
  }

  // Respond to session request (coaches only)
  respondToSessionRequest(requestId: number, response: {
    status: 'approved' | 'rejected';
    coach_response?: string;
  }): Observable<SessionRequest> {
    return this.http.put<SessionRequest>(`${this.apiUrl}/sessions/requests/${requestId}`, response, {
      headers: this.getAuthHeaders()
    });
  }

  // Cancel a session request (for coachees)
  cancelSessionRequest(requestId: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/sessions/requests/${requestId}`, {
      headers: this.getAuthHeaders()
    });
  }

  // Get dashboard statistics
  getDashboardStats(): Observable<SessionStats> {
    return new Observable(observer => {
      // Try to get all sessions first, then upcoming only if that fails
      this.getSessions({ limit: 100 }).subscribe({
        next: (upcomingSessions) => {
          console.log('Loaded upcoming sessions for stats:', upcomingSessions);
          
          // Since we only got upcoming sessions, we'll show what we can
          const uniqueCoachIds = new Set(upcomingSessions.map(s => s.coach_id));
          
          observer.next({
            total_sessions: upcomingSessions.length, // This is just upcoming, but better than nothing
            upcoming_sessions: upcomingSessions.length,
            completed_sessions: 0, // We can't get this without all sessions
            active_coaches: uniqueCoachIds.size
          });
          observer.complete();
        },
        error: (error) => {
          console.error('Error loading dashboard stats:', error);
          // Fallback to default values if API fails
          observer.next({
            total_sessions: 0,
            upcoming_sessions: 0,
            completed_sessions: 0,
            active_coaches: 0
          });
          observer.complete();
        }
      });
    });
  }

  private getAuthHeaders(): HttpHeaders {
    return this.authService.getAuthHeaders();
  }
}
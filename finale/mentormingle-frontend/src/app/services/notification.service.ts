import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthService } from './auth';

export interface Notification {
  id: number;
  type: 'session_request' | 'request_approved' | 'request_rejected' | 'session_reminder' | 'session_cancelled';
  title: string;
  message: string;
  is_read: boolean;
  related_id?: number;
  session_link?: string;
  created_at: string;
}



export interface DashboardData {
  user: {
    id: number;
    first_name: string;
    last_name: string;
    role: string;
    profile_image_url?: string;
  };
  notifications: {
    recent: Notification[];
    unread_count: number;
  };
  recent_activity: {
    session_requests: any[];
  };
}

@Injectable({
  providedIn: 'root'
})
export class NotificationService {
  private http = inject(HttpClient);
  private authService = inject(AuthService);
  private baseUrl = 'http://localhost:8000';
  private apiUrl = `${this.baseUrl}/notifications`;
  private userApiUrl = `${this.baseUrl}/users`;

  /**
   * Get all notifications for the current user - SIMPLIFIED
   */
  getNotifications(): Observable<Notification[]> {
    const headers = this.authService.getAuthHeaders();
    return this.http.get<Notification[]>(this.apiUrl, { headers });
  }



  /**
   * Get dashboard data including recent notifications
   */
  getDashboardData(): Observable<DashboardData> {
    const headers = this.authService.getAuthHeaders();
    return this.http.get<DashboardData>(`${this.userApiUrl}/me/dashboard`, { headers });
  }

  /**
   * Get notification type icon
   */
  getNotificationIcon(type: string): string {
    switch (type) {
      case 'session_request':
        return 'event_available';
      case 'request_approved':
        return 'check_circle';
      case 'request_rejected':
        return 'cancel';
      case 'session_reminder':
        return 'schedule';
      case 'session_cancelled':
        return 'event_busy';
      default:
        return 'notifications';
    }
  }

  /**
   * Get notification type color
   */
  getNotificationColor(type: string): 'primary' | 'success' | 'warning' | 'error' | 'info' {
    switch (type) {
      case 'session_request':
        return 'info';
      case 'request_approved':
        return 'success';
      case 'request_rejected':
        return 'error';
      case 'session_reminder':
        return 'warning';
      case 'session_cancelled':
        return 'error';
      default:
        return 'primary';
    }
  }

  /**
   * Format notification time
   */
  formatNotificationTime(timestamp: string): string {
    const now = new Date();
    const notificationTime = new Date(timestamp);
    const diffMs = now.getTime() - notificationTime.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffHours < 1) {
      const diffMinutes = Math.floor(diffMs / (1000 * 60));
      return diffMinutes < 1 ? 'Just now' : `${diffMinutes}m ago`;
    } else if (diffHours < 24) {
      return `${diffHours}h ago`;
    } else if (diffDays < 7) {
      return `${diffDays}d ago`;
    } else {
      return notificationTime.toLocaleDateString();
    }
  }
}
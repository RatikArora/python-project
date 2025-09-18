import { Injectable } from '@angular/core';
import { Observable, of, combineLatest } from 'rxjs';
import { map } from 'rxjs/operators';
import { SessionService } from './session.service';
import { AuthService } from './auth';

export interface Activity {
  id: string;
  type: 'session_completed' | 'session_scheduled' | 'profile_updated' | 'session_requested' | 'session_approved';
  title: string;
  description: string;
  timestamp: Date;
  icon: string;
  iconColor: 'completed' | 'scheduled' | 'updated' | 'pending';
}

@Injectable({
  providedIn: 'root'
})
export class ActivityService {
  constructor(
    private sessionService: SessionService,
    private authService: AuthService
  ) {}

  getRecentActivities(limit: number = 5): Observable<Activity[]> {
    const currentUser = this.authService.getCurrentUser();
    if (!currentUser) {
      return of([]);
    }

    // Combine different data sources to create activity feed
    return combineLatest([
      this.sessionService.getSessions({ limit: 10, upcoming_only: false }),
      // Add other data sources here (requests, profile updates, etc.)
    ]).pipe(
      map(([sessions]) => {
        const activities: Activity[] = [];

        // Generate activities from sessions
        sessions.forEach(session => {
          const sessionDate = new Date(session.session_date);
          const now = new Date();

          if (sessionDate < now && session.status === 'completed') {
            activities.push({
              id: `session-completed-${session.id}`,
              type: 'session_completed',
              title: `Completed session: ${session.title}`,
              description: `Session with ${session.coach.first_name} ${session.coach.last_name}`,
              timestamp: sessionDate,
              icon: 'check_circle',
              iconColor: 'completed'
            });
          } else if (sessionDate > now) {
            activities.push({
              id: `session-scheduled-${session.id}`,
              type: 'session_scheduled',
              title: `Upcoming session: ${session.title}`,
              description: `Scheduled with ${session.coach.first_name} ${session.coach.last_name}`,
              timestamp: new Date(session.created_at),
              icon: 'event',
              iconColor: 'scheduled'
            });
          }
        });

        // Add some default activities if none exist
        if (activities.length === 0) {
          activities.push(
            {
              id: 'profile-updated',
              type: 'profile_updated',
              title: 'Profile information updated',
              description: 'Your profile has been successfully updated',
              timestamp: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000), // 3 days ago
              icon: 'person',
              iconColor: 'updated'
            },
            {
              id: 'welcome',
              type: 'profile_updated',
              title: 'Welcome to MentorMingle!',
              description: 'Your account has been created and verified',
              timestamp: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000), // 1 week ago
              icon: 'celebration',
              iconColor: 'completed'
            }
          );
        }

        // Sort by timestamp (most recent first) and limit
        return activities
          .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime())
          .slice(0, limit);
      })
    );
  }

  formatActivityTime(timestamp: Date): string {
    const now = new Date();
    const diffMs = now.getTime() - timestamp.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffHours < 1) {
      const diffMinutes = Math.floor(diffMs / (1000 * 60));
      return diffMinutes < 1 ? 'Just now' : `${diffMinutes} minutes ago`;
    } else if (diffHours < 24) {
      return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
    } else if (diffDays < 7) {
      return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
    } else {
      return timestamp.toLocaleDateString();
    }
  }
}
import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatToolbarModule } from '@angular/material/toolbar';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';

import { AuthService, User } from '../../services/auth';
import { SessionService, Session, SessionStats } from '../../services/session.service';
import { UserService, UserProfile } from '../../services/user.service';
import { NotificationService, Notification, DashboardData } from '../../services/notification.service';
import { Navbar } from '../navbar/navbar';
import { StatCard } from '../../shared/stat-card/stat-card';
import { CreateSessionModal } from '../../modals/create-session-modal/create-session-modal';

@Component({
  selector: 'app-dashboard',
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatToolbarModule,
    Navbar,
    StatCard
  ],
  templateUrl: 'dashboard.html',
  styleUrl: 'dashboard.scss'
})
export class Dashboard implements OnInit {
  private authService = inject(AuthService);
  private router = inject(Router);
  private sessionService = inject(SessionService);
  private userService = inject(UserService);
  private notificationService = inject(NotificationService);
  private dialog = inject(MatDialog);
  private snackBar = inject(MatSnackBar);

  currentUser: User | null = null;
  userProfile: UserProfile | null = null;
  dashboardStats: SessionStats | null = null;
  recentNotifications: Notification[] = [];
  notificationCount: number = 0;

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      if (!user) {
        this.router.navigate(['/login']);
      } else {
        this.loadDashboardData();
      }
    });
  }

  private loadDashboardData() {
    // Load user profile for verification status
    if (this.currentUser) {
      this.userService.getMyProfile().subscribe({
        next: (profile: any) => {
          this.userProfile = profile;
        },
        error: (error: any) => {
          console.error('Error loading user profile:', error);
        }
      });
    }
    
    // Load dashboard statistics
    this.sessionService.getDashboardStats().subscribe({
      next: (stats) => {
        this.dashboardStats = stats;
      },
      error: (error) => {
        console.error('Error loading dashboard stats:', error);
        // Set fallback stats
        this.dashboardStats = {
          total_sessions: 0,
          upcoming_sessions: 0,
          completed_sessions: 0,
          active_coaches: 0
        };
      }
    });

    // Load notifications - simple version
    this.notificationService.getNotifications().subscribe({
      next: (notifications) => {
        this.recentNotifications = notifications;
        this.notificationCount = notifications.length;
      },
      error: (error) => {
        console.error('Error loading notifications:', error);
        this.recentNotifications = [];
        this.notificationCount = 0;
      }
    });
  }

  onFindCoaches() {
    this.router.navigate(['/find-coaches']);
  }

  onViewSessions() {
    this.router.navigate(['/sessions']);
  }

  onCreateSession() {
    // Only coaches can create sessions
    if (this.currentUser?.role !== 'coach') {
      this.snackBar.open('Only coaches can create sessions', 'Close', { duration: 3000 });
      return;
    }

    const dialogRef = this.dialog.open(CreateSessionModal, {
      width: '600px',
      maxWidth: '90vw',
      maxHeight: '90vh',
      disableClose: true
    });

    dialogRef.afterClosed().subscribe(result => {
      if (result) {
        this.snackBar.open('Session created successfully!', 'Close', { duration: 3000 });
        this.loadDashboardData(); // Refresh dashboard data
      }
    });
  }

  onViewAllNotifications() {
    console.log('View all notifications - to be implemented');
    // TODO: Navigate to notifications page or open notifications modal
  }

  onViewCoaches() {
    this.router.navigate(['/find-coaches']);
  }

  onBrowseSessions() {
    this.router.navigate(['/sessions']);
  }

  logout() {
    this.authService.logout();
    this.router.navigate(['/login']);
  }

  formatNotificationTime(timestamp: string): string {
    return this.notificationService.formatNotificationTime(timestamp);
  }

  getNotificationIcon(type: string): string {
    return this.notificationService.getNotificationIcon(type);
  }

  getNotificationColor(type: string): string {
    return this.notificationService.getNotificationColor(type);
  }



  isCoach(): boolean {
    return this.currentUser?.role === 'coach';
  }

  isProfileComplete(): boolean {
    const profile = this.userProfile || this.currentUser;
    if (!profile) return false;
    
    const basicFieldsComplete = !!(
      profile.first_name &&
      profile.last_name &&
      profile.email &&
      profile.bio &&
      profile.location
    );

    if (this.isCoach()) {
      // Coaches need additional fields for verification
      const fullProfile = this.userProfile as UserProfile;
      return basicFieldsComplete && fullProfile && !!(
        fullProfile.expertise_areas &&
        fullProfile.hourly_rate &&
        fullProfile.experience_level
      );
    } else {
      // Coachees only need basic fields
      return basicFieldsComplete;
    }
  }

  canBeVerified(): boolean {
    return this.isCoach() && this.isProfileComplete();
  }

  isCoachee(): boolean {
    return this.currentUser?.role === 'coachee';
  }

  calculateEarnings(): number {
    // Simple calculation based on completed sessions
    if (!this.dashboardStats) return 0;
    return this.dashboardStats.completed_sessions * 100; // Assume $100 per session average
  }

  calculateProgress(): number {
    // Simple calculation based on session completion rate
    if (!this.dashboardStats || this.dashboardStats.total_sessions === 0) return 0;
    return Math.round((this.dashboardStats.completed_sessions / this.dashboardStats.total_sessions) * 100);
  }
}

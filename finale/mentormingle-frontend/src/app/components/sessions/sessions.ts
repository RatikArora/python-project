import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTabsModule, MatTabChangeEvent } from '@angular/material/tabs';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatChipsModule } from '@angular/material/chips';

import { AuthService, User } from '../../services/auth';
import { SessionService, Session } from '../../services/session.service';
import { Navbar } from '../navbar/navbar';
import { CreateSessionModal } from '../../modals/create-session-modal/create-session-modal';
import { SessionCard } from '../session-card/session-card';

@Component({
  selector: 'app-sessions',
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatTabsModule,
    MatChipsModule,
    Navbar,
    SessionCard
  ],
  templateUrl: './sessions.html',
  styleUrl: './sessions.scss'
})
export class Sessions implements OnInit {
  private authService = inject(AuthService);
  private router = inject(Router);
  private sessionService = inject(SessionService);
  private dialog = inject(MatDialog);
  private snackBar = inject(MatSnackBar);

  currentUser: User | null = null;
  allSessions: Session[] = [];
  filteredSessions: Session[] = [];
  isLoading = false;
  
  // Stats
  totalSessions = 0;
  upcomingSessions = 0;
  completedSessions = 0;
  activeCoaches = 0;
  
  // Filter state
  selectedTab = 0;
  filterOptions = ['All', 'Upcoming', 'Completed', 'Cancelled'];

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      if (!user) {
        this.router.navigate(['/login']);
      } else {
        this.loadSessions();
      }
    });
  }

  loadSessions() {
    this.isLoading = true;
    
    if (this.isCoach()) {
      // Load coach's own sessions
      this.sessionService.getSessions({ coach_id: this.currentUser?.id }).subscribe({
        next: (sessions: Session[]) => {
          this.allSessions = sessions;
          this.calculateStats();
          this.applyFilter();
          this.isLoading = false;
        },
        error: (error: any) => {
          console.error('Error loading sessions:', error);
          this.snackBar.open('Error loading sessions', 'Close', { duration: 3000 });
          this.isLoading = false;
        }
      });
    } else {
      // Load all available sessions for coachees
      this.sessionService.getSessions({}).subscribe({
        next: (sessions: Session[]) => {
          // Filter only published sessions for coachees
          this.allSessions = sessions.filter(session => 
            session.status === 'published' && 
            new Date(session.session_date) > new Date()
          );
          this.calculateStats();
          this.applyFilter();
          this.isLoading = false;
        },
        error: (error: any) => {
          console.error('Error loading sessions:', error);
          this.snackBar.open('Error loading sessions', 'Close', { duration: 3000 });
          this.isLoading = false;
        }
      });
    }
  }

  private calculateStats() {
    this.totalSessions = this.allSessions.length;
    this.upcomingSessions = this.allSessions.filter(s => s.status === 'upcoming').length;
    this.completedSessions = this.allSessions.filter(s => s.status === 'completed').length;
    
    // Count unique coaches
    const uniqueCoaches = new Set(this.allSessions.map(s => s.coach_id));
    this.activeCoaches = uniqueCoaches.size;
  }

  onTabChange(event: MatTabChangeEvent) {
    this.selectedTab = event.index;
    this.applyFilter();
  }

  private applyFilter() {
    const filter = this.filterOptions[this.selectedTab].toLowerCase();
    
    if (filter === 'all') {
      this.filteredSessions = [...this.allSessions];
    } else {
      this.filteredSessions = this.allSessions.filter(session => 
        session.status.toLowerCase() === filter
      );
    }
  }

  onCreateSession() {
    const dialogRef = this.dialog.open(CreateSessionModal, {
      width: '600px',
      maxWidth: '90vw',
      maxHeight: '90vh',
      disableClose: true
    });

    dialogRef.afterClosed().subscribe(result => {
      if (result) {
        this.snackBar.open('Session created successfully!', 'Close', { duration: 3000 });
        this.loadSessions(); // Refresh sessions data
      }
    });
  }

  onJoinSession(session: Session) {
    // For coachees to join sessions
    if (this.currentUser?.role === 'coachee') {
      this.sessionService.requestToJoinSession(session.id, 'I would like to join this session').subscribe({
        next: (response: any) => {
          console.log('Session request successful:', response);
          this.snackBar.open('Join request sent successfully!', 'Close', { duration: 3000 });
          this.loadSessions();
        },
        error: (error: any) => {
          console.error('Error joining session:', error);
          
          // Check if it's a duplicate request error
          if (error.status === 400 && error.error?.detail?.includes('already requested')) {
            this.snackBar.open('You have already requested to join this session', 'Close', { duration: 3000 });
          } else if (error.status === 400) {
            this.snackBar.open(error.error?.detail || 'Unable to send request', 'Close', { duration: 3000 });
          } else {
            this.snackBar.open('Error sending join request', 'Close', { duration: 3000 });
          }
        }
      });
    }
  }

  onEditSession(session: Session) {
    // Only allow editing for session creators
    if (this.canEditSession(session)) {
      console.log('Edit session:', session);
    }
  }

  canEditSession(session: Session): boolean {
    return this.currentUser?.id === session.coach_id;
  }

  canJoinSession(session: Session): boolean {
    return this.currentUser?.role === 'coachee' && 
           session.status === 'upcoming' && 
           !this.isUserInSession(session);
  }

  private isUserInSession(session: Session): boolean {
    // Check if current user is already in this session
    return session.participants?.some(p => p.id === this.currentUser?.id) || false;
  }

  getStatusColor(status: string): string {
    switch (status.toLowerCase()) {
      case 'upcoming': return '#4CAF50';
      case 'completed': return '#2196F3';
      case 'cancelled': return '#f44336';
      default: return '#9E9E9E';
    }
  }

  formatDate(dateString: string): string {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      weekday: 'short',
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  }

  formatTime(dateString: string): string {
    const date = new Date(dateString);
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  isCoach(): boolean {
    return this.currentUser?.role === 'coach';
  }

  isCoachee(): boolean {
    return this.currentUser?.role === 'coachee';
  }

  getUserRole(): string {
    return this.currentUser?.role || 'coachee';
  }

  getFullImageUrl(imageUrl: string | null | undefined): string {
    if (!imageUrl) return '/assets/default-avatar.svg';
    
    // If it's already a full URL, return as is
    if (imageUrl.startsWith('http://') || imageUrl.startsWith('https://')) {
      return imageUrl;
    }
    
    // If it starts with /uploads, prepend the backend URL
    if (imageUrl.startsWith('/uploads')) {
      return `http://localhost:8000${imageUrl}`;
    }
    
    // If it's a relative path, assume it's under uploads
    return `http://localhost:8000/uploads/${imageUrl}`;
  }
}
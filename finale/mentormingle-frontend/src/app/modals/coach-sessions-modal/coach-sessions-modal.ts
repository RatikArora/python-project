import { Component, Inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogRef, MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';

import { SessionService, Session } from '../../services/session.service';
import { Coach } from '../../services/user.service';
import { AuthService, User } from '../../services/auth';

@Component({
  selector: 'app-coach-sessions-modal',
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatCardModule,
    MatIconModule,
    MatChipsModule,
    MatProgressSpinnerModule,
    MatSnackBarModule
  ],
  templateUrl: './coach-sessions-modal.html',
  styleUrl: './coach-sessions-modal.scss'
})
export class CoachSessionsModal implements OnInit {
  sessions = signal<Session[]>([]);
  isLoading = signal(false);
  currentUser: User | null = null;

  constructor(
    public dialogRef: MatDialogRef<CoachSessionsModal>,
    @Inject(MAT_DIALOG_DATA) public coach: Coach,
    private sessionService: SessionService,
    private authService: AuthService,
    private snackBar: MatSnackBar
  ) {}

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
    });
    this.loadCoachSessions();
  }

  private loadCoachSessions() {
    this.isLoading.set(true);
    this.sessionService.getSessions({
      coach_id: this.coach.id,
      upcoming_only: true,
      status: 'published'
    }).subscribe({
      next: (sessions) => {
        // Filter only available sessions (not full, not cancelled)
        const availableSessions = sessions.filter(session => 
          session.status === 'published' && 
          session.current_participants < session.max_participants
        );
        this.sessions.set(availableSessions);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading coach sessions:', error);
        this.isLoading.set(false);
        this.snackBar.open('Failed to load sessions. Please try again.', 'Close', {
          duration: 3000
        });
      }
    });
  }

  onRequestSession(session: Session) {
    if (!this.currentUser) {
      this.snackBar.open('Please log in to request a session.', 'Close', {
        duration: 3000
      });
      return;
    }

    // Close this modal and emit the session to be requested
    this.dialogRef.close({ action: 'request', session });
  }

  onClose() {
    this.dialogRef.close();
  }

  getSessionDateTime(session: Session): string {
    const date = new Date(session.session_date);
    return date.toLocaleDateString() + ' at ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  getSpotsRemaining(session: Session): number {
    return session.max_participants - session.current_participants;
  }

  getTopicTags(session: Session): string[] {
    if (!session.topic_tags) return [];
    return session.topic_tags.split(',').map(tag => tag.trim());
  }

  getFullImageUrl(imageUrl: string | null | undefined): string {
    if (!imageUrl) return '/assets/default-avatar.png';
    
    if (imageUrl.startsWith('http://') || imageUrl.startsWith('https://')) {
      return imageUrl;
    }
    
    if (imageUrl.startsWith('/uploads')) {
      return `http://localhost:8000${imageUrl}`;
    }
    
    return `http://localhost:8000/uploads/${imageUrl}`;
  }
}
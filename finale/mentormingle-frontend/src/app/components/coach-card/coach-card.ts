import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Coach } from '../../services/user.service';
import { SessionService } from '../../services/session.service';
import { CoachSessionsModal } from '../../modals/coach-sessions-modal/coach-sessions-modal';

@Component({
  selector: 'app-coach-card',
  imports: [
    CommonModule, 
    MatCardModule, 
    MatButtonModule, 
    MatIconModule, 
    MatChipsModule
  ],
  templateUrl: './coach-card.html',
  styleUrl: './coach-card.scss'
})
export class CoachCard {
  @Input() coach!: Coach;
  @Input() showActions: boolean = true;

  constructor(
    private dialog: MatDialog,
    private sessionService: SessionService,
    private snackBar: MatSnackBar
  ) {}
  
  // Mock rating for demo - in real app this would come from backend
  getRating(): number {
    return Math.round((Math.random() * 2 + 2) * 10) / 10;
  }
  
  getReviewCount(): number {
    return Math.floor(Math.random() * 100) + 10; // Mock review count
  }
  
  getExpertiseAreas(): string[] {
    if (!this.coach.expertise_areas) return [];
    return this.coach.expertise_areas.split(',').map(area => area.trim());
  }
  
  onViewProfile() {
    // Implementation for viewing coach profile
    console.log('View profile for coach:', this.coach.id);
  }
  
  onBookSession() {
    const dialogRef = this.dialog.open(CoachSessionsModal, {
      data: this.coach,
      width: '600px',
      maxHeight: '80vh'
    });

    dialogRef.afterClosed().subscribe(result => {
      if (result && result.action === 'request' && result.session) {
        this.requestSession(result.session);
      }
    });
  }

  private requestSession(session: any) {
    // Show a simple prompt for the message (in a real app, you'd want a proper modal)
    const message = prompt('Please enter a message for your session request:');
    if (message) {
      this.sessionService.requestToJoinSession(session.id, message).subscribe({
        next: () => {
          this.snackBar.open('Session request sent successfully!', 'Close', {
            duration: 3000,
            panelClass: ['success-snackbar']
          });
        },
        error: (error) => {
          console.error('Error sending session request:', error);
          let errorMessage = 'Failed to send session request. Please try again.';
          if (error.error?.detail) {
            errorMessage = error.error.detail;
          }
          this.snackBar.open(errorMessage, 'Close', {
            duration: 5000,
            panelClass: ['error-snackbar']
          });
        }
      });
    }
  }

  getFullImageUrl(imageUrl: string | null | undefined): string {
    if (!imageUrl) return '/assets/default-avatar.png';
    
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

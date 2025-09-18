import { Component, Input, Output, EventEmitter, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatChipsModule } from '@angular/material/chips';
import { MatDialog } from '@angular/material/dialog';
import { Session, SessionService } from '../../services/session.service';
import { SessionRequestModal } from '../../modals/session-request-modal/session-request-modal';
import { EditSessionModal } from '../../modals/edit-session-modal/edit-session-modal';

@Component({
  selector: 'app-session-card',
  imports: [
    CommonModule, 
    MatCardModule, 
    MatButtonModule, 
    MatIconModule, 
    MatChipsModule
  ],
  templateUrl: './session-card.html',
  styleUrl: './session-card.scss'
})
export class SessionCard implements OnInit {
  @Input() session!: Session;
  @Input() showActions: boolean = true;
  @Input() userRole: string = 'coachee';
  @Input() currentUser: any = null;
  @Output() joinRequest = new EventEmitter<Session>();
  @Output() sessionUpdated = new EventEmitter<void>();
  
  sessionRequestStatus: string | null = null;

  constructor(
    private dialog: MatDialog,
    private sessionService: SessionService
  ) {}

  ngOnInit() {
    if (this.userRole === 'coachee' && this.currentUser) {
      this.loadRequestStatus();
    }
  }

  private loadRequestStatus() {
    this.sessionService.getMySessionRequests().subscribe({
      next: (requests) => {
        const request = requests.find(r => r.session_id === this.session.id);
        this.sessionRequestStatus = request ? request.status : null;
      },
      error: (error) => {
        console.error('Error loading request status:', error);
      }
    });
  }
  
  getFormattedDate(): string {
    const date = new Date(this.session.session_date);
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric', 
      year: 'numeric' 
    });
  }
  
  getFormattedTime(): string {
    const date = new Date(this.session.session_date);
    return date.toLocaleTimeString('en-US', { 
      hour: 'numeric', 
      minute: '2-digit',
      hour12: true 
    });
  }
  
  getDurationText(): string {
    const hours = Math.floor(this.session.duration_minutes / 60);
    const minutes = this.session.duration_minutes % 60;
    
    if (hours > 0 && minutes > 0) {
      return `${hours}h ${minutes}m`;
    } else if (hours > 0) {
      return `${hours}h`;
    } else {
      return `${minutes}m`;
    }
  }
  
  getStatusColor(): string {
    switch (this.session.status.toLowerCase()) {
      case 'published': return '#34a853';
      case 'draft': return '#9aa0a6';
      case 'full': return '#ea4335';
      case 'completed': return '#1967d2';
      default: return '#9aa0a6';
    }
  }
  
  getAvailableSpots(): number {
    return this.session.max_participants - this.session.current_participants;
  }
  
  onJoinSession() {
    const dialogRef = this.dialog.open(SessionRequestModal, {
      width: '700px',
      maxWidth: '90vw',
      maxHeight: '90vh',
      data: { session: this.session },
      disableClose: false,
      panelClass: 'custom-dialog-container'
    });

    dialogRef.afterClosed().subscribe(result => {
      if (result) {
        console.log('Session request sent successfully');
        this.joinRequest.emit(this.session);
      }
    });
  }
  
  onEditSession() {
    const dialogRef = this.dialog.open(EditSessionModal, {
      width: '600px',
      maxWidth: '90vw',
      maxHeight: '90vh',
      data: { session: this.session },
      disableClose: true
    });

    dialogRef.afterClosed().subscribe(result => {
      if (result) {
        // Emit event to refresh the sessions list
        this.sessionUpdated.emit();
      }
    });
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

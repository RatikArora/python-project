import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTabsModule } from '@angular/material/tabs';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { SessionService, SessionRequest } from '../../services/session.service';
import { AuthService, User } from '../../services/auth';
import { Navbar } from '../navbar/navbar';

@Component({
  selector: 'app-session-requests',
  imports: [
    CommonModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatTabsModule,
    MatChipsModule,
    MatProgressSpinnerModule,
    MatFormFieldModule,
    MatInputModule,
    FormsModule,
    Navbar
  ],
  templateUrl: './session-requests.html',
  styleUrl: './session-requests.scss'
})
export class SessionRequestsComponent implements OnInit {
  currentUser: User | null = null;
  allRequests = signal<SessionRequest[]>([]);
  pendingRequests = signal<SessionRequest[]>([]);
  approvedRequests = signal<SessionRequest[]>([]);
  rejectedRequests = signal<SessionRequest[]>([]);
  isLoading = signal(false);
  responseText: { [key: number]: string } = {};

  constructor(
    private sessionService: SessionService,
    private authService: AuthService,
    private snackBar: MatSnackBar,
    private router: Router
  ) {}

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      if (!user) {
        this.router.navigate(['/login']);
      } else {
        this.isLoading.set(true);
        if (user.role === 'coach') {
          this.loadMySessionRequests();
        } else {
          this.loadCoacheeRequestedSessions();
        }
      }
    });
  }

  loadMySessionRequests() {
    this.isLoading.set(true);
    
    // Get all my sessions first, then get requests for each
    this.sessionService.getSessions({ upcoming_only: false }).subscribe({
      next: (sessions) => {
        const currentUser = this.authService.getCurrentUser();
        if (!currentUser) return;

        // Filter sessions that belong to current coach
        const mySessions = sessions.filter(session => session.coach_id === currentUser.id);
        
        // Get requests for all my sessions
        const requestPromises = mySessions.map(session => 
          this.sessionService.getSessionRequests(session.id).toPromise()
        );

        Promise.all(requestPromises).then(requestArrays => {
          const allRequests = requestArrays.flat().filter(req => req !== undefined) as SessionRequest[];
          
          this.allRequests.set(allRequests);
          this.pendingRequests.set(allRequests.filter(req => req.status === 'pending'));
          this.approvedRequests.set(allRequests.filter(req => req.status === 'approved'));
          this.rejectedRequests.set(allRequests.filter(req => req.status === 'rejected'));
          
          this.isLoading.set(false);
        }).catch(error => {
          console.error('Error loading session requests:', error);
          this.isLoading.set(false);
        });
      },
      error: (error) => {
        console.error('Error loading sessions:', error);
        this.isLoading.set(false);
      }
    });
  }

  respondToRequest(requestId: number, status: 'approved' | 'rejected', response?: string) {
    this.sessionService.respondToSessionRequest(requestId, { 
      status, 
      coach_response: response 
    }).subscribe({
      next: (updatedRequest) => {
        this.snackBar.open(
          `Request ${status} successfully!`, 
          'Close', 
          { duration: 3000 }
        );
        // Clear the response text after successful submission
        if (this.responseText[requestId]) {
          delete this.responseText[requestId];
        }
        this.loadMySessionRequests(); // Reload to get updated data
      },
      error: (error) => {
        console.error('Error responding to request:', error);
        this.snackBar.open(
          `Failed to ${status} request`, 
          'Close', 
          { duration: 3000 }
        );
      }
    });
  }

  getFormattedDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('en-US', { 
      weekday: 'short',
      month: 'short', 
      day: 'numeric', 
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true
    });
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

  getStatusColor(status: string): string {
    switch (status.toLowerCase()) {
      case 'pending': return '#ff9800';
      case 'approved': return '#4caf50';
      case 'rejected': return '#f44336';
      default: return '#9e9e9e';
    }
  }

  getDurationText(minutes: number): string {
    if (minutes < 60) {
      return `${minutes} min`;
    }
    const hours = Math.floor(minutes / 60);
    const remainingMinutes = minutes % 60;
    if (remainingMinutes === 0) {
      return `${hours}h`;
    }
    return `${hours}h ${remainingMinutes}m`;
  }

  getTimeAgo(date: string | Date): string {
    const now = new Date();
    const targetDate = new Date(date);
    const diffInMs = now.getTime() - targetDate.getTime();
    
    const minutes = Math.floor(diffInMs / (1000 * 60));
    const hours = Math.floor(diffInMs / (1000 * 60 * 60));
    const days = Math.floor(diffInMs / (1000 * 60 * 60 * 24));
    
    if (minutes < 60) {
      return minutes <= 1 ? 'just now' : `${minutes} minutes ago`;
    } else if (hours < 24) {
      return hours === 1 ? '1 hour ago' : `${hours} hours ago`;
    } else if (days < 7) {
      return days === 1 ? '1 day ago' : `${days} days ago`;
    } else {
      return targetDate.toLocaleDateString();
    }
  }

  private loadCoacheeRequestedSessions(): void {
    if (!this.currentUser?.id) {
      this.isLoading.set(false);
      return;
    }
    
    console.log('Loading coachee requests for user:', this.currentUser.id);
    
    this.sessionService.getMySessionRequests().subscribe({
      next: (requests: SessionRequest[]) => {
        console.log('Received requests:', requests);
        this.allRequests.set(requests);
        this.pendingRequests.set(requests.filter(req => req.status === 'pending'));
        this.approvedRequests.set(requests.filter(req => req.status === 'approved'));
        this.rejectedRequests.set(requests.filter(req => req.status === 'rejected'));
        
        this.isLoading.set(false);
      },
      error: (error: any) => {
        console.error('Error loading coachee requests:', error);
        let errorMessage = 'Error loading your requests';
        
        if (error.status === 403) {
          errorMessage = 'Access denied. Only coachees can view their requests.';
        } else if (error.status === 401) {
          errorMessage = 'Please log in to view your requests.';
        } else if (error.error?.detail) {
          errorMessage = error.error.detail;
        }
        
        this.snackBar.open(errorMessage, 'Close', { duration: 5000 });
        this.isLoading.set(false);
      }
    });
  }

  isCoach(): boolean {
    return this.currentUser?.role === 'coach';
  }
}
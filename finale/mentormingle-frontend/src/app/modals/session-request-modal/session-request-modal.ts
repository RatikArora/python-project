import { Component, Inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { MatDialogRef, MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBar } from '@angular/material/snack-bar';
import { SessionService, Session } from '../../services/session.service';

@Component({
  selector: 'app-session-request-modal',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatIconModule,
    MatProgressSpinnerModule
  ],
  templateUrl: './session-request-modal.html',
  styleUrl: './session-request-modal.scss'
})
export class SessionRequestModal {
  requestForm: FormGroup;
  isLoading = signal(false);
  session: Session;

  constructor(
    private fb: FormBuilder,
    private sessionService: SessionService,
    private snackBar: MatSnackBar,
    private dialogRef: MatDialogRef<SessionRequestModal>,
    @Inject(MAT_DIALOG_DATA) public data: { session: Session }
  ) {
    this.session = data.session;
    this.requestForm = this.fb.group({
      message: ['']
    });
  }

  getFormattedDateTime(): string {
    const date = new Date(this.session.session_date);
    return date.toLocaleDateString('en-US', { 
      weekday: 'long',
      month: 'long', 
      day: 'numeric', 
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true
    });
  }

  getDurationText(): string {
    const hours = Math.floor(this.session.duration_minutes / 60);
    const minutes = this.session.duration_minutes % 60;
    
    if (hours > 0 && minutes > 0) {
      return `${hours} hour${hours > 1 ? 's' : ''} ${minutes} minutes`;
    } else if (hours > 0) {
      return `${hours} hour${hours > 1 ? 's' : ''}`;
    } else {
      return `${minutes} minutes`;
    }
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

  onSubmit() {
    if (this.isLoading()) return;

    this.isLoading.set(true);
    
    const message = this.requestForm.get('message')?.value || 'I would like to join this session.';
    
    this.sessionService.requestToJoinSession(this.session.id, message).subscribe({
      next: (response) => {
        this.isLoading.set(false);
        this.snackBar.open('Request sent successfully!', 'Close', { 
          duration: 3000,
          panelClass: ['success-snackbar']
        });
        this.dialogRef.close(true);
      },
      error: (error) => {
        this.isLoading.set(false);
        console.error('Error sending request:', error);
        
        let errorMessage = 'Failed to send request. Please try again.';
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

  onCancel() {
    this.dialogRef.close(false);
  }
}
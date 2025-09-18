import { Component, Inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { MatDialogRef, MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatDatepickerModule } from '@angular/material/datepicker';
import { MatNativeDateModule } from '@angular/material/core';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBar } from '@angular/material/snack-bar';
import { SessionService, Session, UpdateSessionRequest, CreateSessionRequest } from '../../services/session.service';

@Component({
  selector: 'app-edit-session-modal',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatIconModule,
    MatSelectModule,
    MatDatepickerModule,
    MatNativeDateModule,
    MatProgressSpinnerModule
  ],
  templateUrl: './edit-session-modal.html',
  styleUrl: './edit-session-modal.scss'
})
export class EditSessionModal {
  sessionForm!: FormGroup;
  isLoading = signal(false);
  session: Session;
  minDate = new Date(); // Today's date as minimum

  topics = [
    'Leadership',
    'Career Development', 
    'Business Strategy',
    'Communication',
    'Team Management',
    'Personal Development',
    'Technical Skills',
    'Entrepreneurship'
  ];

  durations = [
    { value: 15, label: '15 minutes' },
    { value: 30, label: '30 minutes' },
    { value: 45, label: '45 minutes' },
    { value: 60, label: '1 hour' },
    { value: 90, label: '1.5 hours' },
    { value: 120, label: '2 hours' },
    { value: 180, label: '3 hours' },
    { value: 240, label: '4 hours' }
  ];

  formats = [
    { value: 'online', label: 'Online' },
    { value: 'in-person', label: 'In-person' },
    { value: 'hybrid', label: 'Hybrid' }
  ];

  constructor(
    private fb: FormBuilder,
    private sessionService: SessionService,
    private snackBar: MatSnackBar,
    private dialogRef: MatDialogRef<EditSessionModal>,
    @Inject(MAT_DIALOG_DATA) public data: { session: Session }
  ) {
    this.session = data.session;
    this.initForm();
  }

  private initForm() {
    const sessionDate = new Date(this.session.session_date);
    
    this.sessionForm = this.fb.group({
      title: [this.session.title, [Validators.required, Validators.minLength(3)]],
      description: [this.session.description, [Validators.required, Validators.minLength(10)]],
      topic_tags: [this.session.topic_tags || 'Leadership', Validators.required],
      duration_minutes: [this.session.duration_minutes, Validators.required],
      session_date: [sessionDate, [Validators.required]],
      session_time: [this.formatTimeForInput(sessionDate), [Validators.required]],
      format: ['online', Validators.required], // Default or extract from session data
      max_participants: [this.session.max_participants, [Validators.required, Validators.min(1), Validators.max(50)]],
      price: [this.session.price ? parseFloat(this.session.price) : 0, [Validators.min(0)]],
      location: [this.session.location || ''],
      meeting_link: [this.session.meeting_link || ''],
      status: [this.session.status || 'published', Validators.required]
    });
  }

  private formatTimeForInput(date: Date): string {
    return date.toTimeString().slice(0, 5); // HH:MM format
  }

  onSubmit() {
    if (this.sessionForm.invalid || this.isLoading()) {
      this.markFormGroupTouched();
      return;
    }

    this.isLoading.set(true);
    
    const formValue = this.sessionForm.value;
    
    // Combine date and time
    const sessionDate = new Date(formValue.session_date);
    const [hours, minutes] = formValue.session_time.split(':');
    sessionDate.setHours(parseInt(hours), parseInt(minutes));
    
    const updateData: Partial<CreateSessionRequest> = {
      title: formValue.title,
      description: formValue.description,
      topic_tags: formValue.topic_tags,
      duration_minutes: formValue.duration_minutes,
      session_date: sessionDate.toISOString(),
      max_participants: formValue.max_participants,
      price: formValue.price || 0,
      location: formValue.location || undefined,
      meeting_link: formValue.meeting_link || undefined
    };
    
    this.sessionService.updateSession(this.session.id, updateData).subscribe({
      next: (response) => {
        this.isLoading.set(false);
        this.snackBar.open('Session updated successfully!', 'Close', { 
          duration: 3000,
          panelClass: ['success-snackbar']
        });
        this.dialogRef.close(true);
      },
      error: (error) => {
        this.isLoading.set(false);
        console.error('Error updating session:', error);
        
        let errorMessage = 'Failed to update session. Please try again.';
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

  onCancelSession() {
    const confirmCancel = confirm(`Are you sure you want to cancel the session "${this.session.title}"? Participants will be notified.`);
    
    if (confirmCancel) {
      this.isLoading.set(true);
      
      const updateData: UpdateSessionRequest = {
        status: 'cancelled'
      };
      
      this.sessionService.updateSession(this.session.id, updateData).subscribe({
        next: (response) => {
          this.isLoading.set(false);
          this.snackBar.open('Session cancelled successfully!', 'Close', { 
            duration: 3000,
            panelClass: ['success-snackbar']
          });
          this.dialogRef.close('cancelled');
        },
        error: (error) => {
          this.isLoading.set(false);
          console.error('Error cancelling session:', error);
          
          let errorMessage = 'Failed to cancel session. Please try again.';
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

  onDeleteSession() {
    if (this.session.current_participants > 0) {
      this.snackBar.open('Cannot delete session with enrolled participants', 'Close', { 
        duration: 5000,
        panelClass: ['error-snackbar']
      });
      return;
    }

    const confirmDelete = confirm(`Are you sure you want to delete the session "${this.session.title}"? This action cannot be undone.`);
    
    if (confirmDelete) {
      this.isLoading.set(true);
      
      this.sessionService.deleteSession(this.session.id).subscribe({
        next: () => {
          this.isLoading.set(false);
          this.snackBar.open('Session deleted successfully!', 'Close', { 
            duration: 3000,
            panelClass: ['success-snackbar']
          });
          this.dialogRef.close('deleted');
        },
        error: (error) => {
          this.isLoading.set(false);
          console.error('Error deleting session:', error);
          
          let errorMessage = 'Failed to delete session. Please try again.';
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

  private markFormGroupTouched() {
    Object.keys(this.sessionForm.controls).forEach(key => {
      this.sessionForm.get(key)?.markAsTouched();
    });
  }

  getErrorMessage(fieldName: string): string {
    const control = this.sessionForm.get(fieldName);
    if (control?.errors && control.touched) {
      if (control.errors['required']) {
        return `${this.getFieldLabel(fieldName)} is required`;
      }
      if (control.errors['minlength']) {
        return `${this.getFieldLabel(fieldName)} must be at least ${control.errors['minlength'].requiredLength} characters`;
      }
      if (control.errors['min']) {
        return `${this.getFieldLabel(fieldName)} must be at least ${control.errors['min'].min}`;
      }
    }
    return '';
  }

  private getFieldLabel(fieldName: string): string {
    const labels: { [key: string]: string } = {
      title: 'Title',
      description: 'Description',
      session_date: 'Session date',
      session_time: 'Session time',
      duration_minutes: 'Duration',
      max_participants: 'Maximum participants',
      price: 'Price',
      topic_tags: 'Topics',
      location: 'Location',
      meeting_link: 'Meeting link'
    };
    return labels[fieldName] || fieldName;
  }
}
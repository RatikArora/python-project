import { Component, Inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { MatDialogRef, MAT_DIALOG_DATA } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatDatepickerModule } from '@angular/material/datepicker';
import { MatNativeDateModule } from '@angular/material/core';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { SessionService, CreateSessionRequest } from '../../services/session.service';
import { AuthService } from '../../services/auth';

@Component({
  selector: 'app-create-session-modal',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatDatepickerModule,
    MatNativeDateModule,
    MatIconModule,
    MatProgressSpinnerModule,
    MatSnackBarModule
  ],
  templateUrl: './create-session-modal.html',
  styleUrl: './create-session-modal.scss'
})
export class CreateSessionModal {
  sessionForm: FormGroup;
  isLoading = signal(false);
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
    private authService: AuthService,
    private snackBar: MatSnackBar,
    private dialogRef: MatDialogRef<CreateSessionModal>,
    @Inject(MAT_DIALOG_DATA) public data: any
  ) {
    this.sessionForm = this.fb.group({
      title: ['', [Validators.required, Validators.minLength(3)]],
      description: ['', [Validators.required, Validators.minLength(10)]],
      topic_tags: ['', Validators.required],
      duration_minutes: [60, Validators.required],
      session_date: ['', Validators.required],
      session_time: ['', Validators.required],
      format: ['online', Validators.required],
      max_participants: [10, [Validators.required, Validators.min(1), Validators.max(50)]],
      price: [0, [Validators.min(0)]],
      location: [''],
      meeting_link: [''],
      status: ['published', Validators.required]
    });
  }

  onSubmit() {
    if (!this.sessionForm.valid) {
      this.snackBar.open('Please fill in all required fields', 'Close', { duration: 3000 });
      Object.keys(this.sessionForm.controls).forEach(key => {
        const control = this.sessionForm.get(key);
        if (control && control.invalid) {
          control.markAsTouched();
        }
      });
      return;
    }
    
    if (this.sessionForm.valid) {
      this.isLoading.set(true);
      
      const formValue = this.sessionForm.value;
      
      // Fix time handling - create proper UTC datetime
      const sessionDate = new Date(formValue.session_date);
      const [hours, minutes] = formValue.session_time.split(':');
      
      // Create a new date with the selected date and time in local timezone
      const combinedDateTime = new Date(
        sessionDate.getFullYear(),
        sessionDate.getMonth(),
        sessionDate.getDate(),
        parseInt(hours),
        parseInt(minutes),
        0,
        0
      );

      const sessionData: CreateSessionRequest = {
        title: formValue.title,
        description: formValue.description,
        topic_tags: formValue.topic_tags,
        duration_minutes: formValue.duration_minutes,
        session_date: combinedDateTime.toISOString(),
        max_participants: formValue.max_participants,
        price: formValue.price || 0,
        location: formValue.location || null,
        meeting_link: formValue.meeting_link || null
      };

      console.log('Creating session with data:', sessionData);
      console.log('Combined DateTime:', combinedDateTime);
      console.log('ISO String:', combinedDateTime.toISOString());
      
      this.sessionService.createSession(sessionData).subscribe({
        next: (session) => {
          this.isLoading.set(false);
          this.snackBar.open('Session created successfully!', 'Close', { duration: 3000 });
          this.dialogRef.close(session);
        },
        error: (error) => {
          this.isLoading.set(false);
          console.error('Error creating session:', error);
          let errorMessage = 'Failed to create session';
          if (error.error && error.error.detail) {
            errorMessage = error.error.detail;
          } else if (error.message) {
            errorMessage = error.message;
          }
          this.snackBar.open(errorMessage, 'Close', { duration: 5000 });
        }
      });
    }
  }


  onCancel() {
    this.dialogRef.close();
  }

  getErrorMessage(fieldName: string): string {
    const field = this.sessionForm.get(fieldName);
    if (field?.hasError('required')) {
      return `${fieldName.replace('_', ' ')} is required`;
    }
    if (field?.hasError('minlength')) {
      return `${fieldName.replace('_', ' ')} is too short`;
    }
    if (field?.hasError('min')) {
      return `${fieldName.replace('_', ' ')} must be positive`;
    }
    if (field?.hasError('max')) {
      return `Maximum 50 participants allowed`;
    }
    return '';
  }
}

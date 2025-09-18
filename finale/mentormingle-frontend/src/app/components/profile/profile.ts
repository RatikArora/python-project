import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { ReactiveFormsModule, FormBuilder, FormGroup, Validators, FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatInputModule } from '@angular/material/input';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTabsModule } from '@angular/material/tabs';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatSelectModule } from '@angular/material/select';

import { AuthService, User } from '../../services/auth';
import { UserService, UserProfile } from '../../services/user.service';
import { SessionService, Session } from '../../services/session.service';
import { Navbar } from '../navbar/navbar';

@Component({
  selector: 'app-profile',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
    MatCardModule,
    MatButtonModule,
    MatInputModule,
    MatFormFieldModule,
    MatIconModule,
    MatSnackBarModule,
    MatTabsModule,
    MatCheckboxModule,
    MatSelectModule,
    Navbar
  ],
  templateUrl: './profile.html',
  styleUrl: './profile.scss'
})
export class Profile implements OnInit {
  private authService = inject(AuthService);
  private userService = inject(UserService);
  private sessionService = inject(SessionService);
  private router = inject(Router);
  private snackBar = inject(MatSnackBar);
  private fb = inject(FormBuilder);

  currentUser: User | null = null;
  userProfile: UserProfile | null = null;
  profileForm: FormGroup;
  isEditing = false;
  currentPhotoUrl: string | null = null;
  selectedFile: File | null = null;
  allSessions: Session[] = [];

  // Stats from sessions
  totalSessions = 0;
  upcomingSessions = 0;
  completedSessions = 0;
  activeCoaches = 0;

  // Availability settings
  daysOfWeek = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
  availability: any = {};
  timeOptions = [
    { value: '06:00', label: '6:00 AM' },
    { value: '07:00', label: '7:00 AM' },
    { value: '08:00', label: '8:00 AM' },
    { value: '09:00', label: '9:00 AM' },
    { value: '10:00', label: '10:00 AM' },
    { value: '11:00', label: '11:00 AM' },
    { value: '12:00', label: '12:00 PM' },
    { value: '13:00', label: '1:00 PM' },
    { value: '14:00', label: '2:00 PM' },
    { value: '15:00', label: '3:00 PM' },
    { value: '16:00', label: '4:00 PM' },
    { value: '17:00', label: '5:00 PM' },
    { value: '18:00', label: '6:00 PM' },
    { value: '19:00', label: '7:00 PM' },
    { value: '20:00', label: '8:00 PM' }
  ];

  constructor() {
    this.profileForm = this.fb.group({
      first_name: ['', [Validators.required, Validators.minLength(2)]],
      last_name: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      phone: [''],
      location: [''],
      bio: [''],
      timezone: [''],
      expertise_areas: [''],
      hourly_rate: [''],
      experience_level: [''],
      goals: [''],
      interests: ['']
    });

    // Don't initialize availability here - wait for profile data
  }

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      if (!user) {
        this.router.navigate(['/login']);
      } else {
        this.loadProfile();
        this.loadSessions();
      }
    });
  }

  private loadProfile() {
    this.userService.getMyProfile().subscribe({
      next: (profile) => {
        this.userProfile = profile;
        this.currentPhotoUrl = profile.profile_image_url || null;
        this.profileForm.patchValue(profile);
        this.loadAvailabilityFromProfile(profile);
      },
      error: (error) => {
        console.error('Error loading profile:', error);
        this.snackBar.open('Error loading profile', 'Close', { duration: 3000 });
      }
    });
  }

  private loadSessions() {
    this.sessionService.getSessions({}).subscribe({
      next: (sessions: Session[]) => {
        this.allSessions = sessions;
        this.calculateStats();
      },
      error: (error) => {
        console.error('Error loading sessions:', error);
        // Set fallback stats
        this.totalSessions = 0;
        this.upcomingSessions = 0;
        this.completedSessions = 0;
        this.activeCoaches = 0;
      }
    });
  }

  private calculateStats() {
    this.totalSessions = this.allSessions.length;
    this.upcomingSessions = this.allSessions.filter(s => s.status === 'upcoming').length;
    this.completedSessions = this.allSessions.filter(s => s.status === 'completed').length;
    
    // Count unique coaches
    const uniqueCoaches = new Set(this.allSessions.map(s => s.coach_id));
    this.activeCoaches = uniqueCoaches.size;
  }

  toggleEdit() {
    this.isEditing = !this.isEditing;
    if (!this.isEditing && this.userProfile) {
      // Reset form if canceling edit
      this.profileForm.patchValue(this.userProfile);
    }
  }

  onSubmit() {
    if (this.profileForm.valid) {
      const formData = this.profileForm.value;
      
      // Exclude availability_schedule from profile update to prevent overwriting
      const updateData = {
        first_name: formData.first_name,
        last_name: formData.last_name,
        phone: formData.phone,
        location: formData.location,
        bio: formData.bio,
        timezone: formData.timezone,
        expertise_areas: formData.expertise_areas,
        hourly_rate: formData.hourly_rate,
        experience_level: formData.experience_level,
        goals: formData.goals,
        interests: formData.interests
      };
      
      this.userService.updateProfile(updateData).subscribe({
        next: (updatedProfile) => {
          this.userProfile = updatedProfile;
          
          // Save availability if coach
          if (this.isCoach()) {
            this.saveAvailability();
          } else {
            this.isEditing = false;
            this.snackBar.open('Profile updated successfully!', 'Close', { duration: 3000 });
          }
        },
        error: (error) => {
          console.error('Error updating profile:', error);
          this.snackBar.open('Error updating profile', 'Close', { duration: 3000 });
        }
      });
    }
  }
  
  maskEmail(email: string): string {
    if (!email) return '';
    const [name, domain] = email.split('@');
    if (!name || !domain) return email;
    return `${name[0]}*****@${domain}`;
  }

  maskPhone(phone: string): string {
    if (!phone) return '';
    return phone.replace(/.(?=.{4})/g, '*');
  }


  getFieldError(fieldName: string): string {
    const field = this.profileForm.get(fieldName);
    if (field?.hasError('required')) {
      return `${fieldName.replace('_', ' ')} is required`;
    }
    if (field?.hasError('email')) {
      return 'Please enter a valid email';
    }
    if (field?.hasError('minlength')) {
      return `${fieldName.replace('_', ' ')} must be at least ${field.errors?.['minlength']?.requiredLength} characters`;
    }
    return '';
  }

  isCoach(): boolean {
    return this.currentUser?.role === 'coach';
  }

  isCoachee(): boolean {
    return this.currentUser?.role === 'coachee';
  }

  isProfileComplete(): boolean {
    if (!this.userProfile) return false;
    
    const basicFieldsComplete = !!(
      this.userProfile.first_name &&
      this.userProfile.last_name &&
      this.userProfile.email &&
      this.userProfile.bio &&
      this.userProfile.location
    );

    if (this.isCoach()) {
      // Coaches need additional fields for verification
      return basicFieldsComplete && !!(
        this.userProfile.expertise_areas &&
        this.userProfile.hourly_rate &&
        this.userProfile.experience_level
      );
    } else {
      // Coachees only need basic fields
      return basicFieldsComplete;
    }
  }

  canBeVerified(): boolean {
    return this.isCoach() && this.isProfileComplete();
  }

  calculateEarnings(): number {
    // Simple calculation based on completed sessions
    return this.completedSessions * 100; // Assume $100 per session average
  }

  calculateProgress(): number {
    // Simple calculation based on session completion rate
    if (this.totalSessions === 0) return 0;
    return Math.round((this.completedSessions / this.totalSessions) * 100);
  }

  onFileSelected(event: any) {
    const file = event.target.files[0];
    if (file && file.type.startsWith('image/')) {
      // Validate file size (max 5MB)
      if (file.size > 5 * 1024 * 1024) {
        this.snackBar.open('File size must be less than 5MB', 'Close', { duration: 3000 });
        return;
      }

      this.selectedFile = file;
      
      // Create preview URL
      const reader = new FileReader();
      reader.onload = () => {
        this.currentPhotoUrl = reader.result as string;
      };
      reader.readAsDataURL(file);

      // Auto-upload the file
      this.uploadPhoto();
    } else {
      this.snackBar.open('Please select a valid image file', 'Close', { duration: 3000 });
    }
  }

  uploadPhoto() {
    if (!this.selectedFile) return;

    const formData = new FormData();
    formData.append('file', this.selectedFile);

    this.userService.uploadProfileImage(formData).subscribe({
      next: (response: any) => {
        this.currentPhotoUrl = response.profile_image_url;
        this.snackBar.open('Profile photo updated successfully', 'Close', { duration: 3000 });
        // Update the user profile
        if (this.userProfile) {
          this.userProfile.profile_image_url = response.profile_image_url;
        }
        console.log('Profile photo uploaded successfully:', response.profile_image_url);
      },
      error: (error: any) => {
        console.error('Error uploading photo:', error);
        this.snackBar.open('Error uploading photo', 'Close', { duration: 3000 });
        // Reset to previous photo
        this.currentPhotoUrl = this.userProfile?.profile_image_url || null;
      }
    });
  }

  removePhoto() {
    this.userService.removeProfileImage().subscribe({
      next: () => {
        this.currentPhotoUrl = null;
        this.selectedFile = null;
        this.snackBar.open('Profile photo removed', 'Close', { duration: 3000 });
        // Update the user profile
        if (this.userProfile) {
          this.userProfile.profile_image_url = undefined;
        }
      },
      error: (error: any) => {
        console.error('Error removing photo:', error);
        this.snackBar.open('Error removing photo', 'Close', { duration: 3000 });
      }
    });
  }

  getFullImageUrl(imageUrl: string | null | undefined): string | null {
    if (!imageUrl) return null;
    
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



  // Availability methods
  private initializeAvailability() {
    this.daysOfWeek.forEach(day => {
      this.availability[day] = {
        enabled: false,
        startTime: '09:00',
        endTime: '17:00'
      };
    });
  }

  private loadAvailabilityFromProfile(profile: any) {
    if (this.isCoach()) {
      // First initialize with defaults
      this.initializeAvailability();
      
      // Then load from profile if available
      if (profile.availability_schedule) {
        console.log('Loading availability from profile:', profile.availability_schedule);
        Object.keys(profile.availability_schedule).forEach(day => {
          if (this.availability[day]) {
            this.availability[day] = {
              ...this.availability[day],
              ...profile.availability_schedule[day]
            };
          }
        });
        console.log('Loaded availability:', this.availability);
      }
    }
  }

  getDayName(day: string): string {
    return day.charAt(0).toUpperCase() + day.slice(1);
  }

  formatTime(time: string): string {
    const option = this.timeOptions.find(t => t.value === time);
    return option ? option.label : time;
  }

  private saveAvailability() {
    const availabilityData = {
      availability_schedule: this.availability,
      timezone: this.profileForm.get('timezone')?.value || 'UTC'
    };

    this.userService.updateAvailability(availabilityData).subscribe({
      next: () => {
        this.isEditing = false;
        this.snackBar.open('Profile and availability updated successfully!', 'Close', { duration: 3000 });
      },
      error: (error) => {
        console.error('Error updating availability:', error);
        this.isEditing = false;
        this.snackBar.open('Profile updated, but availability update failed', 'Close', { duration: 3000 });
      }
    });
  }
}

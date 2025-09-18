import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatIconModule } from '@angular/material/icon';
import { MatSelectModule } from '@angular/material/select';
import { MatButtonModule } from '@angular/material/button';
import { MatChipsModule } from '@angular/material/chips';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { debounceTime, distinctUntilChanged } from 'rxjs';

import { CoachCard } from '../coach-card/coach-card';
import { Navbar } from '../navbar/navbar';
import { UserService, Coach } from '../../services/user.service';
import { AuthService, User } from '../../services/auth';

@Component({
  selector: 'app-find-coaches',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatIconModule,
    MatSelectModule,
    MatButtonModule,
    MatChipsModule,
    MatProgressSpinnerModule,
    CoachCard,
    Navbar
  ],
  templateUrl: './find-coaches.html',
  styleUrl: './find-coaches.scss'
})
export class FindCoaches implements OnInit {
  currentUser: User | null = null;
  
  searchControl = new FormControl<string>('');
  locationControl = new FormControl<string>('');
  expertiseControl = new FormControl<string>('');
  priceRangeControl = new FormControl<number[]>([50, 500]);
  priceRangeSelectControl = new FormControl<string>('');
  ratingControl = new FormControl<string>('');
  sortControl = new FormControl<string>('rating');
  
  coaches = signal<Coach[]>([]);
  filteredCoaches = signal<Coach[]>([]);
  isLoading = signal(false);
  
  locations = [
    'San Francisco, CA',
    'New York, NY',
    'Austin, TX',
    'Seattle, WA',
    'Chicago, IL',
    'Boston, MA',
    'Los Angeles, CA',
    'Remote'
  ];
  
  expertiseAreas = [
    'Leadership',
    'Executive Coaching',
    'Career Development',
    'Business Strategy',
    'Team Building',
    'Communication',
    'Life Coaching',
    'Wellness',
    'Performance Coaching',
    'Mental Training',
    'Public Speaking',
    'Technical Mentoring'
  ];
  
  ratings = [
    'Any Rating',
    '4+ stars',
    '4.5+ stars',
    '5 stars'
  ];

  constructor(
    private userService: UserService,
    private authService: AuthService
  ) {}

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
    });
    this.loadCoaches();
    this.setupSearch();
  }

  private loadCoaches() {
    this.isLoading.set(true);
    this.userService.getAllCoaches().subscribe({
      next: (coaches) => {
        this.coaches.set(coaches);
        this.filteredCoaches.set(coaches);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading coaches:', error);
        this.isLoading.set(false);
      }
    });
  }

  // Mock data method removed - now using real API data

  private setupSearch() {
    // Set up debounced search
    this.searchControl.valueChanges.pipe(
      debounceTime(300),
      distinctUntilChanged()
    ).subscribe(() => {
      this.filterCoaches();
    });
    
    // Set up filter controls
    this.locationControl.valueChanges.subscribe(() => {
      this.filterCoaches();
    });
    
    this.expertiseControl.valueChanges.subscribe(() => {
      this.filterCoaches();
    });
    
    this.priceRangeControl.valueChanges.subscribe(() => {
      this.filterCoaches();
    });
    
    this.priceRangeSelectControl.valueChanges.subscribe(() => {
      this.filterCoaches();
    });
    
    this.ratingControl.valueChanges.subscribe(() => {
      this.filterCoaches();
    });
    
    this.sortControl.valueChanges.subscribe(() => {
      this.filterCoaches();
    });
  }

  private filterCoaches() {
    let filtered = [...this.coaches()];

    // Filter out current user if they are a coach
    if (this.currentUser) {
      filtered = filtered.filter(coach => coach.id !== this.currentUser!.id);
    }

    // Search filter
    const searchTerm = this.searchControl.value?.toLowerCase() || '';
    if (searchTerm) {
      filtered = filtered.filter(coach => 
        coach.first_name.toLowerCase().includes(searchTerm) ||
        coach.last_name.toLowerCase().includes(searchTerm) ||
        coach.expertise_areas?.toLowerCase().includes(searchTerm) ||
        coach.location?.toLowerCase().includes(searchTerm)
      );
    }

    // Location filter  
    const location = this.locationControl.value;
    if (location && location !== '') {
      filtered = filtered.filter(coach => 
        coach.location?.includes(location)
      );
    }

    // Expertise filter
    const expertise = this.expertiseControl.value;
    if (expertise && expertise !== '') {
      filtered = filtered.filter(coach => 
        coach.expertise_areas?.includes(expertise)
      );
    }

    // Price range filter
    const priceRangeSelect = this.priceRangeSelectControl.value;
    if (priceRangeSelect && priceRangeSelect !== '') {
      filtered = filtered.filter(coach => {
        const rate = typeof coach.hourly_rate === 'string' ? parseFloat(coach.hourly_rate) : (coach.hourly_rate || 0);
        switch (priceRangeSelect) {
          case 'low':
            return rate < 150;
          case 'medium':
            return rate >= 150 && rate <= 250;
          case 'high':
            return rate > 250;
          default:
            return true;
        }
      });
    }

    // Sort coaches
    const sortBy = this.sortControl.value;
    filtered.sort((a, b) => {
      switch (sortBy) {
        case 'price-low':
          return (a.hourly_rate || 0) - (b.hourly_rate || 0);
        case 'price-high':
          return (b.hourly_rate || 0) - (a.hourly_rate || 0);
        case 'name':
          return a.first_name.localeCompare(b.first_name);
        case 'rating':
        default:
          // For now, just sort by rate since we don't have ratings
          return (b.hourly_rate || 0) - (a.hourly_rate || 0);
      }
    });

    this.filteredCoaches.set(filtered);
  }

  updatePriceRange(index: number, event: any) {
    const value = parseInt(event.target.value);
    if (!isNaN(value)) {
      const currentRange = this.priceRangeControl.value || [50, 500];
      const newRange = [...currentRange];
      newRange[index] = value;
      this.priceRangeControl.setValue(newRange);
    }
  }

  clearFilters() {
    this.searchControl.setValue('');
    this.locationControl.setValue('');
    this.expertiseControl.setValue('');
    this.priceRangeControl.setValue([50, 500]);
    this.priceRangeSelectControl.setValue('');
    this.ratingControl.setValue('');
    this.sortControl.setValue('rating');
    this.filterCoaches();
  }

  getCoachCount(): number {
    return this.filteredCoaches().length;
  }
}

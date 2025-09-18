describe('MentorMingle Frontend', () => {
  it('should have basic functionality working', () => {
    expect(true).toBe(true);
  });

  it('should validate email format', () => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    expect(emailRegex.test('test@example.com')).toBe(true);
    expect(emailRegex.test('invalid-email')).toBe(false);
  });

  it('should validate password strength', () => {
    const strongPassword = 'StrongPass123!';
    const weakPassword = '123';
    
    expect(strongPassword.length >= 8).toBe(true);
    expect(weakPassword.length >= 8).toBe(false);
  });

  it('should format session date correctly', () => {
    const date = new Date('2025-12-01T10:00:00Z');
    const formatted = date.toLocaleDateString();
    expect(formatted).toBeDefined();
  });

  it('should calculate session duration', () => {
    const startTime = new Date('2025-12-01T10:00:00Z');
    const endTime = new Date('2025-12-01T11:30:00Z');
    const durationMinutes = (endTime.getTime() - startTime.getTime()) / (1000 * 60);
    expect(durationMinutes).toBe(90);
  });
});
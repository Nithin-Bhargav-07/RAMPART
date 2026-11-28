import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { Lock, User, Mail, ArrowRight, Eye, EyeOff, Sun, Moon, ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import {
  Button,
  Input,
  ErrorBanner,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  RampartMark,
} from '../../components/ui';
import { ApiClientError } from '../../api/client';
import { evaluatePasswordStrength } from '../../utils/passwordStrength';
import { PasswordStrengthIndicator } from '../../components/auth/PasswordStrengthIndicator';

export const RegisterPage: React.FC = () => {
  const { register, isAuthenticated, isLoading } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname || '/app';

  const passwordStrength = useMemo(
    () => evaluatePasswordStrength(password, username),
    [password, username]
  );

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, isLoading, navigate, from]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    const trimmedName = fullName.trim();
    const trimmedUsername = username.trim();
    const trimmedEmail = email.trim();

    if (!trimmedName) {
      setErrorMessage('Please enter your full name.');
      return;
    }

    if (trimmedUsername.length < 3) {
      setErrorMessage('Username must be at least 3 characters long.');
      return;
    }

    if (!/^[a-zA-Z0-9_\-\.]+$/.test(trimmedUsername)) {
      setErrorMessage('Username may only contain letters, numbers, underscores, hyphens, and dots.');
      return;
    }

    if (!trimmedEmail || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(trimmedEmail)) {
      setErrorMessage('Please provide a valid email address.');
      return;
    }

    if (password.length < 8) {
      setErrorMessage('Password must be at least 8 characters long.');
      return;
    }

    if (password !== confirmPassword) {
      setErrorMessage('Passwords do not match.');
      return;
    }

    setIsSubmitting(true);
    try {
      await register({
        full_name: trimmedName,
        username: trimmedUsername,
        email: trimmedEmail,
        password,
        confirm_password: confirmPassword,
      });
      navigate(from, { replace: true });
    } catch (err) {
      if (err instanceof ApiClientError) {
        setErrorMessage(err.message);
      } else if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage('Failed to create account. Please verify your details.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen w-full flex flex-col justify-center items-center p-4 bg-brand-ivory dark:bg-brand-slate-shell transition-colors">
      {/* Top right theme toggle */}
      <div className="absolute top-4 right-4">
        <button
          type="button"
          onClick={toggleTheme}
          className="flex h-9 w-9 items-center justify-center rounded-lg border border-stone-200 dark:border-brand-slate-border text-stone-600 dark:text-stone-300 hover:bg-stone-100 dark:hover:bg-slate-800 transition-colors"
          aria-label="Toggle theme"
        >
          {theme === 'dark' ? (
            <Sun className="h-4 w-4 text-amber-400" />
          ) : (
            <Moon className="h-4 w-4 text-stone-600" />
          )}
        </button>
      </div>

      <div className="w-full max-w-md space-y-6 my-8">
        {/* Brand Header */}
        <div className="flex flex-col items-center text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2.5 group">
            <div className="h-11 w-11 rounded-xl bg-[#1F1F1F] dark:bg-white flex items-center justify-center text-white dark:text-[#1F1F1F] shadow-2xs group-hover:bg-[#333333] dark:group-hover:bg-[#E5E5E5] transition-colors">
              <RampartMark className="h-6 w-6 text-white dark:text-[#1F1F1F]" />
            </div>
            <span className="font-mono font-bold tracking-[0.18em] text-2xl text-stone-900 dark:text-stone-100">
              RAMPART
            </span>
          </Link>
          <p className="text-xs uppercase font-mono tracking-widest text-stone-500 dark:text-stone-400">
            Autonomous Progressive Rollout Safety
          </p>
        </div>

        {/* Register Card */}
        <Card className="shadow-lg border-[#E5E5E5] dark:border-[#2B3241]">
          <CardHeader>
            <CardTitle className="text-lg">Create Account</CardTitle>
            <CardDescription>
              Register a new account in your RAMPART workspace.
            </CardDescription>
          </CardHeader>

          <CardContent>
            {errorMessage && (
              <ErrorBanner
                title="Registration failed"
                message={errorMessage}
                onDismiss={() => setErrorMessage(null)}
                className="mb-4"
              />
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Full Name"
                type="text"
                autoComplete="name"
                autoFocus
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Jane Doe"
                leftIcon={<User className="h-4 w-4" />}
                disabled={isSubmitting}
              />

              <Input
                label="Username"
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="janedoe"
                helperText="Letters, numbers, underscores, hyphens, and dots"
                leftIcon={<User className="h-4 w-4" />}
                disabled={isSubmitting}
              />

              <Input
                label="Email Address"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@example.com"
                leftIcon={<Mail className="h-4 w-4" />}
                disabled={isSubmitting}
              />

              <div className="space-y-1">
                <Input
                  label="Password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  leftIcon={<Lock className="h-4 w-4" />}
                  rightAction={
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="text-stone-400 hover:text-stone-600 dark:hover:text-stone-300 p-1"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  }
                  disabled={isSubmitting}
                />
                <PasswordStrengthIndicator strength={passwordStrength} showWhenEmpty={false} />
              </div>

              <Input
                label="Confirm Password"
                type={showConfirmPassword ? 'text' : 'password'}
                autoComplete="new-password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••••••"
                leftIcon={<Lock className="h-4 w-4" />}
                rightAction={
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="text-stone-400 hover:text-stone-600 dark:hover:text-stone-300 p-1"
                    aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                  >
                    {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                }
                disabled={isSubmitting}
              />

              <div className="flex items-center gap-2 p-2.5 rounded-lg bg-[#F4F4F4] dark:bg-[#12151D]/60 border border-[#E5E5E5] dark:border-[#2B3241] text-2xs text-[#777777] dark:text-[#A1A5B5]">
                <ShieldCheck className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4] shrink-0" />
                <span>
                  Self-registered accounts receive <strong>DEVELOPER</strong> role with read-only access.
                </span>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="md"
                className="w-full mt-2"
                isLoading={isSubmitting}
                rightIcon={<ArrowRight className="h-4 w-4" />}
              >
                Create Account
              </Button>
            </form>

            <div className="mt-5 text-center text-xs text-[#777777] dark:text-[#A1A5B5]">
              Already have an account?{' '}
              <Link to="/login" className="text-[#1F1F1F] dark:text-white hover:underline font-semibold">
                Sign In
              </Link>
            </div>
          </CardContent>
        </Card>

        {/* Security Notice */}
        <div className="text-center text-2xs text-stone-500 dark:text-stone-400 font-mono space-y-1">
          <p>Argon2id Hashing • HttpOnly Cookies • CSRF Protected</p>
          <p>
            <Link to="/" className="text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-white hover:underline">
              ← Return to overview
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Lock, User, CheckCircle2, ArrowRight, Eye, EyeOff, Sun, Moon } from 'lucide-react';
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

export const SetupPage: React.FC = () => {
  const { setup, setupRequired, isAuthenticated, isLoading } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const passwordStrength = useMemo(
    () => evaluatePasswordStrength(password, username),
    [password, username]
  );

  useEffect(() => {
    if (isLoading) return;
    if (setupRequired === false && !isAuthenticated) {
      navigate('/login', { replace: true });
    } else if (isAuthenticated) {
      navigate('/app', { replace: true });
    }
  }, [setupRequired, isAuthenticated, isLoading, navigate]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    const trimmedUsername = username.trim();
    if (trimmedUsername.length < 3) {
      setErrorMessage('Username must be at least 3 characters.');
      return;
    }

    if (!/^[a-zA-Z0-9_\-\.]+$/.test(trimmedUsername)) {
      setErrorMessage('Username may only contain letters, numbers, underscores, hyphens, and dots.');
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
      await setup({
        username: trimmedUsername,
        password,
      });
      navigate('/app', { replace: true });
    } catch (err) {
      if (err instanceof ApiClientError) {
        setErrorMessage(err.message);
      } else if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage('Failed to configure administrator account.');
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

      <div className="w-full max-w-md space-y-6">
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
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-2xs font-mono font-semibold uppercase bg-[#F6F7ED] text-[#1F1F1F] dark:bg-[#202635] dark:text-[#ECECF4] border border-[#E5E5E5] dark:border-[#2B3241]">
            <CheckCircle2 className="h-3 w-3 text-[#59B99A]" /> Initial System Setup
          </div>
        </div>

        {/* Setup Card */}
        <Card className="shadow-lg border-[#E5E5E5] dark:border-[#2B3241]">
          <CardHeader>
            <CardTitle className="text-lg">Create Primary Administrator</CardTitle>
            <CardDescription>
              Configure the single operator account for this RAMPART instance.
              This one-time setup establishes the root administrative session.
            </CardDescription>
          </CardHeader>

          <CardContent>
            {errorMessage && (
              <ErrorBanner
                title="Configuration error"
                message={errorMessage}
                onDismiss={() => setErrorMessage(null)}
                className="mb-4"
              />
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Admin Username"
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                helperText="Allowed: letters, numbers, _, -, ."
                leftIcon={<User className="h-4 w-4" />}
                disabled={isSubmitting}
              />

              <div className="space-y-2">
                <Input
                  label="Admin Password"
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
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? 'Hide admin password' : 'Show admin password'}
                      title={showPassword ? 'Hide admin password' : 'Show admin password'}
                      disabled={isSubmitting}
                      className="p-1 rounded text-stone-400 hover:text-stone-600 dark:text-stone-500 dark:hover:text-stone-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#1F1F1F] dark:focus-visible:ring-white transition-colors disabled:opacity-50"
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4" aria-hidden="true" />
                      ) : (
                        <Eye className="h-4 w-4" aria-hidden="true" />
                      )}
                    </button>
                  }
                  disabled={isSubmitting}
                />
                <PasswordStrengthIndicator strength={passwordStrength} />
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
                    onClick={() => setShowConfirmPassword((prev) => !prev)}
                    aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                    title={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                    disabled={isSubmitting}
                    className="p-1 rounded text-stone-400 hover:text-stone-600 dark:text-stone-500 dark:hover:text-stone-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#1F1F1F] dark:focus-visible:ring-white transition-colors disabled:opacity-50"
                  >
                    {showConfirmPassword ? (
                      <EyeOff className="h-4 w-4" aria-hidden="true" />
                    ) : (
                      <Eye className="h-4 w-4" aria-hidden="true" />
                    )}
                  </button>
                }
                disabled={isSubmitting}
              />

              <Button
                type="submit"
                variant="primary"
                size="md"
                className="w-full mt-2"
                isLoading={isSubmitting}
                rightIcon={<ArrowRight className="h-4 w-4" />}
              >
                Complete Setup & Launch Console
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Security Notice */}
        <div className="text-center text-2xs text-stone-500 dark:text-stone-400 font-mono space-y-1">
          <p>Single-Administrator Boundary • Passwords hashed with Argon2id</p>
          <p>
            <Link to="/" className="text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-white hover:underline">
              ← Return to landing page
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

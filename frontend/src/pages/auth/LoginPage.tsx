import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { Lock, User, ArrowRight, Eye, EyeOff, Sun, Moon } from 'lucide-react';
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

export const LoginPage: React.FC = () => {
  const { login, isAuthenticated, setupRequired, isLoading } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname || '/app';

  useEffect(() => {
    if (isLoading) return;
    if (setupRequired) {
      navigate('/setup', { replace: true });
    } else if (isAuthenticated) {
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, setupRequired, isLoading, navigate, from]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!username.trim() || !password) {
      setErrorMessage('Please provide both username/email and password.');
      return;
    }

    setIsSubmitting(true);
    try {
      await login({ username: username.trim(), password });
      navigate(from, { replace: true });
    } catch (err) {
      if (err instanceof ApiClientError) {
        setErrorMessage(err.message);
      } else if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage('Failed to sign in. Please verify your credentials.');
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
          <p className="text-xs uppercase font-mono tracking-widest text-stone-500 dark:text-stone-400">
            Autonomous Progressive Rollout Safety
          </p>
        </div>

        {/* Login Card */}
        <Card className="shadow-lg border-[#E5E5E5] dark:border-[#2B3241]">
          <CardHeader>
            <CardTitle className="text-lg">Welcome back</CardTitle>
            <CardDescription>
              Sign in to your RAMPART workspace.
            </CardDescription>
          </CardHeader>

          <CardContent>
            {errorMessage && (
              <ErrorBanner
                title="Authentication failed"
                message={errorMessage}
                onDismiss={() => setErrorMessage(null)}
                className="mb-4"
              />
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Username or Email"
                type="text"
                autoComplete="username"
                autoFocus
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="username or name@company.com"
                leftIcon={<User className="h-4 w-4" />}
                disabled={isSubmitting}
              />

              <Input
                label="Password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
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

              <Button
                type="submit"
                variant="primary"
                size="md"
                className="w-full mt-2"
                isLoading={isSubmitting}
                rightIcon={<ArrowRight className="h-4 w-4" />}
              >
                Sign In
              </Button>
            </form>

            <div className="mt-5 text-center text-xs text-stone-600 dark:text-stone-400">
              Don't have an account?{' '}
              <Link to="/register" className="text-[#1F1F1F] dark:text-white hover:underline font-semibold">
                Create an account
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

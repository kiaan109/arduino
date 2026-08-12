import Image from 'next/image';
import Link from 'next/link';
import {
  ArrowUpRight,
  Cpu,
  Layers,
  Sparkles,
  Wand2,
  Zap,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Html as FuturisticHero } from '@/components/ui/hero-futuristic';

const NAV_LINKS = [
  { label: 'Product', href: '#features' },
  { label: 'Showcase', href: '#showcase' },
  { label: 'Pricing', href: '#pricing' },
];

const FEATURES = [
  {
    icon: Wand2,
    title: 'Generative Studio',
    description:
      'Turn a single prompt into a full creative pipeline — concept, iteration, and final render — without leaving the canvas.',
  },
  {
    icon: Cpu,
    title: 'Real-time GPU Compute',
    description:
      'WebGPU-accelerated rendering means every effect, from bloom to depth-of-field, updates live as you work.',
  },
  {
    icon: Layers,
    title: 'Infinite Layers',
    description:
      'Stack unlimited generative layers and blend them non-destructively, just like a professional compositor.',
  },
  {
    icon: Zap,
    title: 'Instant Export',
    description:
      'Ship straight to web, mobile, or print with export presets tuned for every platform your team ships to.',
  },
];

export default function Home() {
  return (
    <div className="flex flex-1 flex-col bg-black text-foreground">
      {/* Nav */}
      <header className="fixed inset-x-0 top-0 z-50 border-b border-white/10 bg-black/40 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <Link href="#" className="flex items-center gap-2 text-lg font-bold tracking-tight text-white">
            <Sparkles className="h-5 w-5 text-primary" aria-hidden />
            Nova
          </Link>

          <nav className="hidden items-center gap-8 text-sm text-muted-foreground md:flex">
            {NAV_LINKS.map((link) => (
              <Link key={link.href} href={link.href} className="transition-colors hover:text-white">
                {link.label}
              </Link>
            ))}
          </nav>

          <Button size="sm" asChild>
            <Link href="#pricing">
              Get started
              <ArrowUpRight className="h-4 w-4" />
            </Link>
          </Button>
        </div>
      </header>

      {/* Hero */}
      <FuturisticHero />

      {/* Features */}
      <section id="features" className="relative border-t border-white/10 bg-black py-32">
        <div className="mx-auto max-w-7xl px-6">
          <div className="max-w-2xl">
            <span className="text-xs font-semibold uppercase tracking-[0.2em] text-accent">
              Capabilities
            </span>
            <h2 className="mt-4 text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
              Everything you need to{' '}
              <span className="bg-gradient-to-r from-[#ff2d8e] via-[#a855f7] to-[#00e5ff] bg-clip-text text-transparent">
                ship faster
              </span>
              .
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Nova pairs a real-time WebGPU renderer with a generative pipeline
              so your ideas go from prompt to production in one session.
            </p>
          </div>

          <div className="mt-16 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {FEATURES.map(({ icon: Icon, title, description }) => (
              <div
                key={title}
                className="group rounded-2xl border border-white/10 bg-white/[0.03] p-6 transition-colors duration-300 hover:border-primary/60"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/5 text-primary">
                  <Icon className="h-5 w-5" aria-hidden />
                </div>
                <h3 className="mt-5 text-lg font-semibold text-white">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                  {description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Showcase */}
      <section id="showcase" className="relative border-t border-white/10 bg-[#0a0a0a] py-32">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-16 px-6 lg:grid-cols-2">
          <div>
            <span className="text-xs font-semibold uppercase tracking-[0.2em] text-accent">
              Showcase
            </span>
            <h2 className="mt-4 text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
              Built for teams who ship in public.
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              From concept boards to shader-driven landing pages, Nova&apos;s
              generative canvas keeps every collaborator in sync — no handoff,
              no lag.
            </p>
            <ul className="mt-8 space-y-4 text-sm text-muted-foreground">
              {[
                'Live multiplayer canvas with sub-second sync',
                'Version history for every generative layer',
                'One-click handoff to production-ready code',
              ].map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
                  {item}
                </li>
              ))}
            </ul>
            <Button variant="secondary" size="lg" className="mt-10" asChild>
              <Link href="#pricing">
                See it in action
                <ArrowUpRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>

          <div className="relative aspect-4/3 overflow-hidden rounded-2xl border border-white/10">
            <Image
              src="https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1200&q=80"
              alt="Abstract generative code visualization"
              fill
              sizes="(min-width: 1024px) 50vw, 100vw"
              className="object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent" />
          </div>
        </div>
      </section>

      {/* CTA */}
      <section id="pricing" className="relative border-t border-white/10 bg-black py-32">
        <div className="mx-auto max-w-4xl px-6 text-center">
          <h2 className="text-4xl font-extrabold tracking-tight text-white sm:text-6xl">
            Start building your{' '}
            <span className="bg-gradient-to-r from-[#ff2d8e] to-[#00e5ff] bg-clip-text text-transparent">
              dream
            </span>{' '}
            today.
          </h2>
          <p className="mx-auto mt-6 max-w-xl text-lg text-muted-foreground">
            Free while in beta. No credit card required.
          </p>
          <div className="mt-10 flex items-center justify-center gap-4">
            <Button size="lg">
              Get started free
              <ArrowUpRight className="h-4 w-4" />
            </Button>
            <Button size="lg" variant="secondary">
              Book a demo
            </Button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/10 bg-black py-12">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-6 px-6 text-sm text-muted-foreground sm:flex-row">
          <div className="flex items-center gap-2 text-white">
            <Sparkles className="h-4 w-4 text-primary" aria-hidden />
            <span className="font-semibold">Nova</span>
          </div>
          <p>© {new Date().getFullYear()} Nova Labs. All rights reserved.</p>
          <div className="flex gap-6">
            <Link href="#" className="hover:text-white">
              Twitter
            </Link>
            <Link href="#" className="hover:text-white">
              GitHub
            </Link>
            <Link href="#" className="hover:text-white">
              Discord
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

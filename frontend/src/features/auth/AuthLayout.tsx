import type { ReactNode } from 'react';
import { ShieldCheck } from 'lucide-react';
import authHeroImg from '@/assets/auth-hero.jpg';

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="grid min-h-screen bg-white lg:grid-cols-[minmax(20rem,0.8fr)_1.2fr]">
      <aside className="hidden flex-col justify-between bg-navy p-12 text-white lg:flex xl:p-16">
        <div className="flex items-center gap-3 text-xl font-semibold">
          <ShieldCheck aria-hidden="true" />
          Staffora
        </div>
        <div className="my-6 max-w-sm space-y-6">
          <img
            src={authHeroImg}
            alt=""
            aria-hidden="true"
            className="w-full max-w-[300px] rounded-xl border border-white/10 object-cover shadow-lg"
          />
          <div className="border-t border-white/30 pt-6">
            <p className="text-4xl font-semibold leading-tight tracking-tight">
              Your workforce workspace
            </p>
            <p className="mt-4 text-base leading-relaxed text-slate-200">
              Manage employee records, review compliance deadlines and organise
              the working week.
            </p>
          </div>
        </div>
        <p className="text-sm text-slate-300">
          HR and compliance for UK businesses
        </p>
      </aside>
      <div className="flex items-center justify-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-md">
          <div className="mb-6 flex items-center gap-2 text-lg font-semibold lg:hidden">
            <ShieldCheck className="text-primary-600" />
            Staffora
          </div>
          {children}
        </div>
      </div>
    </main>
  );
}

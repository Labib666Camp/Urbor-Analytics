<script>
  import "../app.css";
  import { Home, Map as MapIcon, User, Droplets } from 'lucide-svelte';
  import { page } from '$app/stores';
</script>

<div class="min-h-[100dvh] bg-slate-950 flex items-center justify-center p-0 md:p-8">
  
  <div class="w-full h-[100dvh] md:h-[850px] md:max-w-[400px] bg-slate-950 md:rounded-[3rem] overflow-hidden md:shadow-2xl md:border-[8px] md:border-slate-900 relative flex flex-col ring-1 ring-white/10">
    
    <main class="flex-1 overflow-y-auto no-scrollbar relative bg-slate-950 pb-20">
      <slot />
    </main>

    {#if $page.url.pathname !== '/analyze'}
      <nav class="absolute bottom-0 w-full h-[88px] bg-slate-900/90 backdrop-blur-xl border-t border-white/5 flex justify-around items-center px-2 pb-6 pt-2 z-50">
        
        <a href="/" class="flex flex-col items-center gap-1 w-16 group">
          <div class="p-1.5 rounded-xl transition-colors {$page.url.pathname === '/' ? 'text-emerald-400' : 'text-slate-500 group-hover:text-slate-300'}">
            <Home size={24} strokeWidth={2.5} />
          </div>
          <span class="text-[10px] font-medium {$page.url.pathname === '/' ? 'text-emerald-400' : 'text-slate-600'}">Home</span>
        </a>

        <a href="/analyze" class="relative -top-6 group">
          <div class="absolute inset-0 bg-emerald-500 rounded-full blur opacity-40 group-hover:opacity-60 transition-opacity"></div>
          <div class="relative bg-gradient-to-tr from-emerald-400 to-cyan-400 p-4 rounded-full shadow-xl text-slate-900 transform transition-transform group-hover:scale-105 group-active:scale-95">
            <MapIcon size={28} strokeWidth={2.5} />
          </div>
        </a>



        <a href="/profile" class="flex flex-col items-center gap-1 w-16 group">
          <div class="p-1.5 rounded-xl transition-colors {$page.url.pathname === '/profile' ? 'text-emerald-400' : 'text-slate-500 group-hover:text-slate-300'}">
            <User size={24} strokeWidth={2.5} />
          </div>
          <span class="text-[10px] font-medium {$page.url.pathname === '/profile' ? 'text-emerald-400' : 'text-slate-600'}">Profile</span>
        </a>
      </nav>
    {/if}
  </div>
</div>
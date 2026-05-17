<script>
  import { goto } from '$app/navigation';
  import { userStore } from '$lib/stores.js';
  import { MapPin, Sprout, ArrowRight, Loader2 } from 'lucide-svelte';
  import Splash from '$lib/components/Splash.svelte';

  // State
  let showSplash = true;
  let mode = 'login'; // 'login' or 'register'
  let loading = false;

  // Form Data
  let phone = "";
  let fullName = "";
  let district = "Satkhira"; // Default
  let selectedCrops = [];
  let gpsLat = 0, gpsLon = 0;
  let gpsStatus = "idle"; // idle, locating, done

  const districts = ["Satkhira", "Khulna", "Bagerhat", "Barisal", "Bhola", "Patuakhali", "Cox's Bazar"];
  const cropList = ["Rice (Aman)", "Rice (Boro)", "Shrimp (Bagda)", "Shrimp (Galda)", "Watermelon", "Sunflower", "Mung Bean"];

  // Toggle Crop Selection
  function toggleCrop(crop) {
    if (selectedCrops.includes(crop)) selectedCrops = selectedCrops.filter(c => c !== crop);
    else selectedCrops = [...selectedCrops, crop];
  }

  // Get GPS
  function getLoc() {
    gpsStatus = "locating";
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        gpsLat = pos.coords.latitude;
        gpsLon = pos.coords.longitude;
        gpsStatus = "done";
      },
      (err) => { alert("Location failed"); gpsStatus = "idle"; }
    );
  }

  // Handle Submit
  async function handleSubmit() {
    // Validate Phone (11 digits, numbers only)
    if (!/^\d{11}$/.test(phone)) return alert("Phone must be exactly 11 digits (e.g., 01712345678)");

    loading = true;
    const endpoint = mode === 'login' ? 'login' : 'register';
    
    const payload = mode === 'login' 
      ? { phone }
      : { 
          full_name: fullName, 
          phone, 
          district, 
          crops: selectedCrops,
          lat: gpsLat,
          lon: gpsLon
        };

    try {
      const res = await fetch(`/api/v1/auth/${endpoint}`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
      });

      const data = await res.json();
      
      if (!res.ok) throw new Error(data.detail);

      // Success! Save user and redirect
      userStore.set(data.user);
      goto('/'); // Go to Dashboard

    } catch (e) {
      alert(e.message);
    } finally {
      loading = false;
    }
  }
</script>

{#if showSplash}
  <Splash onFinish={() => showSplash = false} />
{:else}
  <div class="min-h-full bg-slate-950 p-6 flex flex-col justify-center animate-in fade-in duration-700">
    
    <div class="text-center mb-8">
      <div class="w-16 h-16 bg-slate-900 rounded-2xl mx-auto mb-4 flex items-center justify-center border border-slate-800 shadow-xl">
        <img src="/logo.png" alt="Logo" class="w-10 h-10 object-contain" />
      </div>
      <h1 class="text-2xl font-bold text-white mb-1">Urbor Analytics</h1>
      <p class="text-slate-500 text-sm">Coastal Farming Intelligence</p>
    </div>

    <div class="bg-slate-900/50 border border-slate-800 rounded-3xl p-6 backdrop-blur-sm">
      
      <div class="flex bg-slate-950 p-1 rounded-xl mb-6">
        <button on:click={() => mode='login'} class="flex-1 py-2 text-sm font-bold rounded-lg transition-all {mode==='login' ? 'bg-slate-800 text-white shadow' : 'text-slate-500'}">Login</button>
        <button on:click={() => mode='register'} class="flex-1 py-2 text-sm font-bold rounded-lg transition-all {mode==='register' ? 'bg-emerald-500 text-slate-900 shadow' : 'text-slate-500'}">Register</button>
      </div>

      {#if mode === 'login'}
        <div class="space-y-4">
          <div>
            <label class="text-xs text-slate-400 font-bold ml-1 mb-1 block">Phone Number</label>
            <input bind:value={phone} type="tel" maxlength="11" placeholder="01712345678" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-4 text-white text-lg tracking-widest focus:border-emerald-500 outline-none" />
          </div>
        </div>

      {:else}
        <div class="space-y-4 h-[350px] overflow-y-auto pr-2 no-scrollbar">
          
          <div>
            <label class="text-xs text-slate-400 font-bold ml-1 block">Full Name</label>
            <input bind:value={fullName} type="text" placeholder="Your Name" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-white focus:border-emerald-500 outline-none" />
          </div>

          <div>
            <label class="text-xs text-slate-400 font-bold ml-1 block">Phone (11 Digits)</label>
            <input bind:value={phone} type="tel" maxlength="11" placeholder="017........" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-white focus:border-emerald-500 outline-none" />
          </div>

          <div>
            <label class="text-xs text-slate-400 font-bold ml-1 block">District</label>
            <select bind:value={district} class="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-white focus:border-emerald-500 outline-none appearance-none">
              {#each districts as dist} <option value={dist}>{dist}</option> {/each}
            </select>
          </div>

          <button on:click={getLoc} class="w-full py-3 border border-dashed border-slate-600 rounded-xl flex items-center justify-center gap-2 text-sm font-medium {gpsStatus==='done' ? 'text-emerald-400 border-emerald-500/50 bg-emerald-500/10' : 'text-slate-400'}">
            <MapPin size={16} /> 
            {gpsStatus === 'idle' ? 'Tap to get GPS Location' : gpsStatus === 'locating' ? 'Locating...' : 'Location Set ✓'}
          </button>

          <div>
            <label class="text-xs text-slate-400 font-bold ml-1 block mb-2">Crops you grow</label>
            <div class="flex flex-wrap gap-2">
              {#each cropList as crop}
                <button on:click={() => toggleCrop(crop)} class="px-3 py-1.5 rounded-lg text-xs font-medium border transition-all {selectedCrops.includes(crop) ? 'bg-emerald-500 text-slate-900 border-emerald-500' : 'bg-slate-950 text-slate-400 border-slate-800'}">
                  {crop}
                </button>
              {/each}
            </div>
          </div>
        </div>
      {/if}

      <button on:click={handleSubmit} disabled={loading} class="w-full mt-6 bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-900 font-bold py-4 rounded-xl shadow-lg shadow-emerald-500/20 hover:scale-[1.02] transition-transform flex items-center justify-center gap-2">
        {#if loading} <Loader2 size={20} class="animate-spin"/> {:else} {mode==='login'?'Login':'Create Account'} <ArrowRight size={20} /> {/if}
      </button>

    </div>
  </div>
{/if}
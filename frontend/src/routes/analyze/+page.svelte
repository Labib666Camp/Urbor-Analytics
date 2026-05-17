<script>
  import Map from '$lib/components/Map.svelte';
  import { Loader2, ArrowLeft, Save, Map as MapIcon } from 'lucide-svelte';
  import AnalyticsPanel from '$lib/components/AnalyticsPanel.svelte';
  import { goto } from '$app/navigation';
  import { lastFetchTime, userStore } from '$lib/stores.js';
  import { get } from 'svelte/store';

  let analysisData = null;
  let currentCoords = null;
  let heatmapUrl = null; // Store for the tile URL
  let isLoading = false;
  let showSaveModal = false;
  let farmName = "";

  let overlayColor = "#34d399"; 

  // Tutorial State
  let tutorialStep = 0; // 0: Welcome, 1: Draw, 2: Analyze/Edit, 3: Save
  let scanDirty = false; // True if polygon edited but not re-analyzed 

  // --- 1. Analysis Logic ---
  async function handlePolygonCreated(event) {
    currentCoords = event.detail.coordinates;
    isLoading = true;
    heatmapUrl = null; // Reset previous map

    try {
      // Step A: Get Data Analysis
      const response = await fetch('/api/v1/analyze-farm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ coordinates: currentCoords, crop_type: "Rice" })
      });
      
      if (!response.ok) throw new Error("Analysis failed");
      analysisData = await response.json();
      
      // Step B: Get Heatmap Visualization
      const mapResponse = await fetch('/api/v1/get-heatmap-url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ coordinates: currentCoords, crop_type: "Rice" })
      });
      
      if (mapResponse.ok) {
        const mapData = await mapResponse.json();
        heatmapUrl = mapData.tile_url;
      }

      // Determine Status Color
      if (analysisData.salinity_index > 0.4) overlayColor = "#ef4444"; 
      else if (analysisData.ndvi < 0.3) overlayColor = "#f97316"; 
      else overlayColor = "#34d399";
      
    } catch (err) { 
      console.error(err);
      alert("Analysis Error: " + err.message); 
    } finally { 
      isLoading = false; 
    }
  }

  function handlePolygonUpdate(event) {
    currentCoords = event.detail.coordinates;
    scanDirty = true;
    if (tutorialStep === 2) {
        // Show tooltip or hint that they need to click update
    }
  }

  async function updateAnalysis() {
    if (!currentCoords) return;
    scanDirty = false;
    await handlePolygonCreated({ detail: { coordinates: currentCoords } });
  }

  // --- 2. Save Logic ---
  async function saveFarm() {
    if (!farmName) return alert("Please enter a name");

    const user = get(userStore);
    if (!user) return alert("You must be logged in to save.");

    const safeNdvi = analysisData?.ndvi || 0;
    const safeSalinity = analysisData?.salinity_index || 0;
    const safeAdvice = analysisData?.ai_recommendation || "No advice generated.";

    let statusText = "Healthy";
    if (safeSalinity > 0.4) statusText = "Risk";

    const payload = {
      user_id: user.id,
      name: farmName,
      crop_type: "Rice",
      coordinates: currentCoords,
      status: statusText,
      ndvi: safeNdvi,
      salinity: safeSalinity,
      ai_advice: safeAdvice
    };

    try {
      const res = await fetch('/api/v1/farms', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
      });
      
      if(res.ok) {
        lastFetchTime.set(0); // Invalidate Cache
        goto('/'); 
      } else {
        const err = await res.json();
        alert("Save Failed: " + (err.detail || "Unknown error"));
      }
    } catch(e) { 
      console.error(e);
      alert("Network Error"); 
    }
  }
</script>

<div class="h-full flex flex-col bg-slate-900 relative">
  <div class="absolute top-4 left-4 z-10">
    <a href="/" class="bg-slate-900/80 p-3 rounded-full text-white backdrop-blur-md border border-white/10"><ArrowLeft size={20}/></a>
  </div>

  <div class="flex-1 relative z-0">
    <Map on:polygonCreated={(e) => { handlePolygonCreated(e); tutorialStep = 2; }} on:polygonUpdated={handlePolygonUpdate} polygonColor={overlayColor} {heatmapUrl} />
    
    <!-- Tutorial Overlays -->
    {#if tutorialStep === 1}
        <div class="absolute top-20 left-1/2 -translate-x-1/2 bg-slate-900/90 text-white px-4 py-2 rounded-full border border-emerald-500/50 shadow-xl animate-bounce pointer-events-none">
            👇 Click points on map to draw boundary
        </div>
    {/if}

    {#if tutorialStep === 2 && scanDirty}
         <div class="absolute top-20 left-1/2 -translate-x-1/2 bg-amber-500 text-slate-900 px-6 py-2 rounded-full font-bold shadow-xl animate-pulse pointer-events-none">
            ⚠️ Analysis Outdated - Click "Update Analysis" below
        </div>
    {/if}
  </div>

  {#if analysisData}
    <div class="absolute bottom-0 w-full z-20 bg-slate-950/95 rounded-t-3xl p-6 border-t border-white/10 max-h-[70vh] overflow-y-auto">
      <AnalyticsPanel data={analysisData} />
      
      {#if !showSaveModal}
        {#if scanDirty}
            <button on:click={updateAnalysis} class="w-full mt-4 bg-amber-500 hover:bg-amber-600 text-slate-900 py-3 rounded-xl font-bold flex items-center justify-center gap-2 animate-pulse">
                <Loader2 size={20} /> Update Analysis
            </button>
        {:else}
            <button on:click={() => showSaveModal=true} class="w-full mt-4 bg-emerald-500 hover:bg-emerald-600 text-slate-900 py-4 rounded-xl font-bold flex items-center justify-center gap-2">
                <Save size={20} /> Save Land
            </button>
        {/if}
      {:else}
        <div class="mt-4">
          <input bind:value={farmName} type="text" placeholder="Land Name" class="w-full bg-slate-900 p-3 rounded-xl text-white border border-slate-700 mb-3" />
          <div class="flex gap-3">
             <button on:click={saveFarm} class="flex-1 bg-emerald-500 py-3 rounded-xl font-bold text-slate-900">Confirm</button>
             <button on:click={() => showSaveModal=false} class="px-4 py-3 bg-slate-800 text-white rounded-xl">Cancel</button>
          </div>
        </div>
      {/if}
    </div>
  {/if}

  {#if isLoading}
    <div class="absolute bottom-10 left-0 w-full flex justify-center z-50 px-6">
      <div class="bg-slate-900/90 backdrop-blur-md px-6 py-4 rounded-2xl flex items-center gap-4 border border-white/10">
        <Loader2 size={24} class="animate-spin text-emerald-400" />
        <span class="text-sm font-bold text-white">Analyzing...</span>
      </div>
    </div>
  {/if}


  <!-- Welcome Tutorial Modal -->
  {#if tutorialStep === 0}
    <div class="absolute inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-6">
        <div class="bg-slate-900 border border-slate-700 p-8 rounded-3xl max-w-md w-full shadow-2xl relative overflow-hidden">
            <div class="absolute top-0 left-0 w-full h-2 bg-gradient-to-r from-emerald-500 to-blue-500"></div>
            
            <div class="w-16 h-16 bg-slate-800 rounded-2xl flex items-center justify-center mb-6 text-emerald-400">
                <MapIcon size={32} />
            </div>

            <h2 class="text-2xl font-bold text-white mb-2">Setup Your Farm</h2>
            <p class="text-slate-400 mb-8 leading-relaxed">
                We need to map your land to provide accurate satellite insights. 
                Follow the steps to draw your farm's boundary.
            </p>

            <button on:click={() => tutorialStep = 1} class="w-full bg-emerald-500 hover:bg-emerald-400 text-slate-900 py-4 rounded-xl font-bold text-lg transition-all transform hover:scale-[1.02]">
                Start Mapping
            </button>
        </div>
    </div>
  {/if}
</div>
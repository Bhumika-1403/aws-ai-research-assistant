import { useCallback, useEffect, useMemo, useState } from "react";
import AcademicHubView from "./components/AcademicHubView";
import ConceptBotWidget from "./components/ConceptBotWidget";
import HistoryView from "./components/HistoryView";
import OverviewView from "./components/OverviewView";
import ResearchForm from "./components/ResearchForm";
import ResearchResult from "./components/ResearchResult";
import SettingsView from "./components/SettingsView";
import SidebarNav from "./components/SidebarNav";
import SourcesLibraryView from "./components/SourcesLibraryView";
import StatusPanel from "./components/StatusPanel";
import TopBar, { AWS_REGION_OPTIONS } from "./components/TopBar";
import {
  clearHistory,
  deleteHistoryItem,
  fetchHealth,
  fetchHistory,
  fetchOverview,
  fetchSettings,
  fetchSourcesLibrary,
  runDiagnostics,
  runResearch,
  sendFollowUp,
  toggleSaveResearch,
  updateSettings,
} from "./services/api";

const PAGE_TITLES = {
  overview: "Platform Overview",
  research: "New Research",
  academic: "PhD & Specialized Research Hub",
  history: "Research History",
  saved: "Saved Research",
  sources: "Sources Library",
  settings: "Workspace Settings",
};

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const [health, setHealth] = useState(null);
  const [healthStatus, setHealthStatus] = useState("checking");
  const [lastCheckedAt, setLastCheckedAt] = useState(null);
  const [statusModalOpen, setStatusModalOpen] = useState(false);
  const [isRefreshingHealth, setIsRefreshingHealth] = useState(false);

  const [settings, setSettings] = useState(null);
  const [isSavingSettings, setIsSavingSettings] = useState(false);
  const [diagnostics, setDiagnostics] = useState(null);
  const [isRunningDiagnostics, setIsRunningDiagnostics] = useState(false);

  const [overview, setOverview] = useState(null);
  const [history, setHistory] = useState([]);
  const [historySearch, setHistorySearch] = useState("");
  const [savedSearch, setSavedSearch] = useState("");
  const [sourcesLibrary, setSourcesLibrary] = useState([]);
  const [isSourcesLoading, setIsSourcesLoading] = useState(false);

  const [activeResult, setActiveResult] = useState(null);
  const [prefillQuestion, setPrefillQuestion] = useState("");
  const [prefillProfile, setPrefillProfile] = useState("general");
  const [isResearching, setIsResearching] = useState(false);
  const [isSendingFollowUp, setIsSendingFollowUp] = useState(false);
  const [isHistoryBusy, setIsHistoryBusy] = useState(false);

  const [toastMessage, setToastMessage] = useState("");
  const [errorBanner, setErrorBanner] = useState("");

  function showToast(message) {
    setToastMessage(message);
    window.setTimeout(() => {
      setToastMessage((prev) => (prev === message ? "" : prev));
    }, 3600);
  }

  const refreshHealth = useCallback(async () => {
    setIsRefreshingHealth(true);
    setHealthStatus("checking");
    try {
      const data = await fetchHealth();
      setHealth(data);
      setHealthStatus("online");
      setLastCheckedAt(new Date().toISOString());
    } catch (err) {
      setHealthStatus("offline");
      setErrorBanner(err.message || "Unable to connect to the FastAPI backend.");
    } finally {
      setIsRefreshingHealth(false);
    }
  }, []);

  const refreshWorkspaceData = useCallback(async () => {
    try {
      const [settingsData, overviewData, historyData, sourcesData] = await Promise.all([
        fetchSettings(),
        fetchOverview(),
        fetchHistory(),
        fetchSourcesLibrary(),
      ]);
      setSettings(settingsData);
      setOverview(overviewData);
      setHistory(historyData?.items || []);
      setSourcesLibrary(sourcesData?.items || []);
      if (historyData?.items?.length > 0) {
        setActiveResult((prev) => prev || historyData.items[0]);
      }
    } catch (err) {
      setErrorBanner(err.message || "Failed to load workspace data.");
    }
  }, []);

  useEffect(() => {
    refreshHealth();
    refreshWorkspaceData();
  }, [refreshHealth, refreshWorkspaceData]);

  const selectedRegion = settings?.selected_aws_region || health?.selected_aws_region || "us-east-1";
  const regionName = useMemo(() => {
    const match = (settings?.available_regions || AWS_REGION_OPTIONS).find(
      (r) => r.code === selectedRegion
    );
    return match ? match.name : selectedRegion;
  }, [settings, selectedRegion]);

  async function handleUpdateSettings(updates) {
    setIsSavingSettings(true);
    setErrorBanner("");
    try {
      const updated = await updateSettings(updates);
      setSettings(updated);
      await refreshHealth();
      await refreshWorkspaceData();
      if (updates.selected_aws_region) {
        showToast(
          `Target AWS region updated to ${updated.aws_region_name} (${updated.selected_aws_region}) — Target Only`
        );
      } else {
        showToast("Workspace settings saved.");
      }
    } catch (err) {
      setErrorBanner(err.message || "Failed to update settings.");
    } finally {
      setIsSavingSettings(false);
    }
  }

  async function handleRunResearch({ question, depth, research_profile = "general" }) {
    setIsResearching(true);
    setErrorBanner("");
    setActiveTab("research");
    try {
      const report = await runResearch({
        question,
        depth,
        research_profile,
        aws_region: selectedRegion,
      });
      setActiveResult(report);
      setPrefillQuestion("");
      await refreshWorkspaceData();
      setHealthStatus("online");
    } catch (err) {
      setErrorBanner(err.message || "Failed to generate research brief.");
    } finally {
      setIsResearching(false);
    }
  }

  async function handleSendFollowUp(itemId, message) {
    setIsSendingFollowUp(true);
    setErrorBanner("");
    try {
      const updatedReport = await sendFollowUp(itemId, message);
      setActiveResult(updatedReport);
      await refreshWorkspaceData();
    } catch (err) {
      setErrorBanner(err.message || "Failed to send follow-up question.");
    } finally {
      setIsSendingFollowUp(false);
    }
  }

  async function handleLaunchFromOverview(question) {
    setPrefillQuestion(question);
    await handleRunResearch({
      question,
      depth: settings?.default_depth || "standard",
      research_profile: "general",
    });
  }

  async function handleLaunchProfileResearch(topic, profileId) {
    setPrefillQuestion(topic);
    setPrefillProfile(profileId);
    await handleRunResearch({
      question: topic,
      depth: profileId === "phd_academic" ? "deep" : settings?.default_depth || "standard",
      research_profile: profileId,
    });
  }

  async function handleToggleSave(itemId, nextSaved) {
    setIsHistoryBusy(true);
    setErrorBanner("");
    try {
      const updated = await toggleSaveResearch(itemId, nextSaved);
      if (activeResult?.id === itemId) {
        setActiveResult(updated);
      }
      await refreshWorkspaceData();
      showToast(nextSaved ? "Added to Saved Research." : "Removed from Saved Research.");
    } catch (err) {
      setErrorBanner(err.message || "Failed to update bookmark state.");
    } finally {
      setIsHistoryBusy(false);
    }
  }

  async function handleDeleteHistory(itemId) {
    setIsHistoryBusy(true);
    setErrorBanner("");
    try {
      await deleteHistoryItem(itemId);
      if (activeResult?.id === itemId) {
        setActiveResult(null);
      }
      await refreshWorkspaceData();
      showToast("Research entry deleted.");
    } catch (err) {
      setErrorBanner(err.message || "Could not delete entry.");
    } finally {
      setIsHistoryBusy(false);
    }
  }

  async function handleClearHistory(savedOnly = null) {
    setIsHistoryBusy(true);
    setErrorBanner("");
    try {
      await clearHistory(savedOnly);
      setActiveResult(null);
      await refreshWorkspaceData();
      showToast("Research entries cleared.");
    } catch (err) {
      setErrorBanner(err.message || "Could not clear history.");
    } finally {
      setIsHistoryBusy(false);
    }
  }

  async function handleRefreshSources() {
    setIsSourcesLoading(true);
    try {
      const data = await fetchSourcesLibrary();
      setSourcesLibrary(data?.items || []);
    } catch (err) {
      setErrorBanner(err.message || "Could not refresh Sources Library.");
    } finally {
      setIsSourcesLoading(false);
    }
  }

  async function handleRunDiagnostics() {
    setIsRunningDiagnostics(true);
    setErrorBanner("");
    try {
      const result = await runDiagnostics();
      setDiagnostics(result);
      await refreshHealth();
    } catch (err) {
      setErrorBanner(err.message || "Diagnostics check failed.");
    } finally {
      setIsRunningDiagnostics(false);
    }
  }

  function handleOpenReport(item) {
    setActiveResult(item);
    setActiveTab("research");
  }

  const filteredHistory = useMemo(() => {
    const q = historySearch.trim().toLowerCase();
    if (!q) return history;
    return history.filter(
      (item) =>
        item.question.toLowerCase().includes(q) ||
        item.aws_region.toLowerCase().includes(q)
    );
  }, [history, historySearch]);

  const savedItems = useMemo(() => {
    const saved = history.filter((item) => item.is_saved);
    const q = savedSearch.trim().toLowerCase();
    if (!q) return saved;
    return saved.filter(
      (item) =>
        item.question.toLowerCase().includes(q) ||
        item.aws_region.toLowerCase().includes(q)
    );
  }, [history, savedSearch]);

  const recentQuestions = useMemo(
    () => history.map((item) => item.question),
    [history]
  );

  return (
    <div className="enterprise-shell" data-theme={settings?.theme || "midnight"}>
      <SidebarNav
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        historyCount={history.length}
        savedCount={history.filter((i) => i.is_saved).length}
        sourcesCount={sourcesLibrary.length}
        isMobileOpen={mobileNavOpen}
        onCloseMobile={() => setMobileNavOpen(false)}
      />

      <div className="workspace-column">
        <TopBar
          selectedRegion={selectedRegion}
          regions={settings?.available_regions}
          onRegionChange={(code) => handleUpdateSettings({ selected_aws_region: code })}
          isSavingRegion={isSavingSettings}
          health={health}
          healthStatus={healthStatus}
          onOpenStatusPanel={() => setStatusModalOpen(true)}
          onToggleMobileNav={() => setMobileNavOpen((prev) => !prev)}
          activePageTitle={PAGE_TITLES[activeTab]}
        />

        <main className="workspace-main">
          {toastMessage && (
            <div className="toast-banner" role="status" aria-live="polite">
              <span>{toastMessage}</span>
            </div>
          )}

          {errorBanner && (
            <div className="error-banner" role="alert">
              <span>{errorBanner}</span>
              <button
                type="button"
                className="banner-close-btn"
                onClick={() => setErrorBanner("")}
                aria-label="Dismiss error"
              >
                &times;
              </button>
            </div>
          )}

          {activeTab === "overview" && (
            <OverviewView
              overview={overview}
              selectedRegion={selectedRegion}
              regionName={regionName}
              activeTopic={activeResult?.question || ""}
              onLaunchQuery={handleLaunchFromOverview}
              onOpenReport={handleOpenReport}
              onNavigate={setActiveTab}
            />
          )}

          {activeTab === "research" && (
            <div className="view-stack">
              <ResearchForm
                onSubmit={handleRunResearch}
                isLoading={isResearching}
                defaultDepth={settings?.default_depth || "standard"}
                recentQuestions={recentQuestions}
                prefillQuestion={prefillQuestion}
                prefillProfile={prefillProfile}
              />
              <ResearchResult
                result={activeResult}
                isLoading={isResearching}
                onToggleSave={handleToggleSave}
                onSendFollowUp={handleSendFollowUp}
                isSendingFollowUp={isSendingFollowUp}
              />
            </div>
          )}

          {activeTab === "academic" && (
            <AcademicHubView onLaunchProfileResearch={handleLaunchProfileResearch} />
          )}

          {activeTab === "history" && (
            <HistoryView
              title="Research History"
              subtitle="All queries persisted in local SQLite storage across sessions."
              items={filteredHistory}
              searchQuery={historySearch}
              onSearchChange={setHistorySearch}
              onOpenReport={handleOpenReport}
              onToggleSave={handleToggleSave}
              onDeleteItem={handleDeleteHistory}
              onClearAll={handleClearHistory}
              isBusy={isHistoryBusy}
            />
          )}

          {activeTab === "saved" && (
            <HistoryView
              title="Saved Research"
              subtitle="Your bookmarked research reports, papers, citations, and visual references."
              items={savedItems}
              savedOnly
              searchQuery={savedSearch}
              onSearchChange={setSavedSearch}
              onOpenReport={handleOpenReport}
              onToggleSave={handleToggleSave}
              onDeleteItem={handleDeleteHistory}
              onClearAll={handleClearHistory}
              isBusy={isHistoryBusy}
            />
          )}

          {activeTab === "sources" && (
            <SourcesLibraryView
              sources={sourcesLibrary}
              onRefresh={handleRefreshSources}
              isLoading={isSourcesLoading}
            />
          )}

          {activeTab === "settings" && (
            <SettingsView
              settings={settings}
              onUpdateSettings={handleUpdateSettings}
              isSaving={isSavingSettings}
              diagnostics={diagnostics}
              onRunDiagnostics={handleRunDiagnostics}
              isRunningDiagnostics={isRunningDiagnostics}
            />
          )}
        </main>
      </div>

      <StatusPanel
        isOpen={statusModalOpen}
        onClose={() => setStatusModalOpen(false)}
        health={health}
        healthStatus={healthStatus}
        lastCheckedAt={lastCheckedAt}
        selectedRegion={selectedRegion}
        regionName={regionName}
        onRefresh={refreshHealth}
        isRefreshing={isRefreshingHealth}
      />

      <ConceptBotWidget activeQuestion={activeResult?.question || ""} />
    </div>
  );
}

Scriptname LucyCompanionSensorScript extends Quest

Actor Property LucyRef Auto
ObjectReference Property Vault111ExitMarkerRef Auto
GlobalVariable Property GlobWaitMode Auto
GlobalVariable Property GlobRecruited Auto
GlobalVariable Property GlobAffinity Auto
Potion Property CmdAskItem Auto
Potion Property CmdFollowWaitItem Auto
Potion Property CmdLoreItem Auto
Potion Property CmdSummonItem Auto
Potion Property CmdChatItem Auto
Armor Property Vault33SuitItem Auto
Book Property LucyJournalItem Auto
Message Property MesgRecruitMenu Auto
Message Property MesgCompanionMenu Auto
Message Property MesgStoryIntro Auto
Message Property MesgAffinityStatus Auto
Message Property MesgPerkUnlocked Auto
Perk Property CompLucyPerk Auto

ActorValue RadsAV = None

bool bInitialized = false
bool bFaceRefreshedV2 = false
bool bCompanionSystemV3 = false
bool bCompanionSystemV4 = false
bool bCompanionSystemV5 = false
bool bCompanionSystemV6 = false
bool bCompanionSystemV7 = false
bool bCompanionSystemV8 = false
bool bCompanionSystemV9 = false
bool bCompanionSystemV10 = false
bool bRecruitDeclined = false
bool bHasGreetedAtV111 = false
bool bTier500Reached = false
bool bTier750Reached = false
bool bPerkGranted = false
bool bWasInCombat = false
bool bWasBleedingOut = false
bool bWasInPowerArmor = false
bool bWasOverEncumbered = false
bool bWasTrespassing = false
bool bWasRadioOn = false
int iLastRadioFreq = 0
bool bWasLocCleared = false
int iHeartbeatCounter = 0
float fLastCombatStartRT = -999.0
float fLastCombatEndRT = -999.0
float fLastCombatTauntRT = -999.0
float fLastKillBarkRT = -999.0
float fLastCombatActivityRT = -999.0
float fLastHurtRT = -999.0
float fLastPlayerHurtRT = -999.0
float fLastAffinityBarkRT = -999.0
float fLastVanillaTalkRT = -999.0
float fLastPlayerPickupRT = -999.0
float fLastPlayerGearRT = -999.0
float fLastPlayerSwimRT = -999.0
float fLastPlayerRadsRT = -999.0
float fLastPlayerDropRT = -999.0
float fLastPlayerSitRT = -999.0
float fLastPlayerGetUpRT = -999.0
float fLastPlayerSleepRT = -999.0
float fLastPlayerWaitRT = -999.0
float fLastPlayerLockRT = -999.0
float fLastPlayerHackRT = -999.0
float fLastPlayerModRT = -999.0
float fLastPlayerSneakRT = -999.0
float fLastPlayerPART = -999.0
float fLastPlayerEncumbRT = -999.0
float fLastPlayerTrespassRT = -999.0
float fLastPlayerRadioRT = -999.0
float fLastLocClearedRT = -999.0
float fLastPlayerFallRT = -999.0
float fLastPlayerVertRT = -999.0
float fLastPlayerCrippleRT = -999.0
float fLastGameTime = -1.0
int iPrevTickLoc = 0
int iLastPlayerHP = 100
int iLastPlayerRads = 0
int iLastLocFID = 0
int iLastLucyWeapFID = 0
int iLastLucyArmorFID = 0
int iLastGivenItemFID = 0
string sLastGivenItemKind = ""
int iLastPlayerWeapFID = 0
int iLastPlayerArmorFID = 0
int iLastPlayerGearFID = 0
string sLastPlayerGearKind = ""
int iLastPlayerPickupFID = 0
string sLastPlayerPickupKind = ""
int iLastDroppedItemFID = 0
int iLastFurnitureFID = 0
int iLastModsCrafted = -1
int iSitModsBaseline = 0
int iLastSleepWaitHours = 1
bool bRemoteEventsRegistered = false
int iSensorEventsVersion = 0
int iLastTelemetryLocFID = -1
int iLastTelemetryCellFID = -1
float fLastTelemetrySyncRT = -999.0
bool bHasCachedWorldMeta = false
bool bCachedInterior = false
int iCachedWSFID = 0
int iCachedWthrFID = 0
int iCachedWthrClass = 0
int iCachedLightLevel = 75
string sCachedGameHour = "12:00"
int iCachedDaysPassed = 1
int iCachedPlayerWeapFID = 0
int iCachedLucyWeapFID = 0
int iCachedLucyDistM = 2
int iCachedLucyAffinity = 250
bool bCachedLucyActive = false
bool bLastVanillaBusy = false
bool bOurSayStarted = false
bool bSayAckLoggedForCurrent = false
int iOurSaySeq = 0
string sLastEvSrc = ""
float fLastEvDetectRT = -999.0
float fLastDiagRT = -999.0
float fLastSnapshotEmitRT = -999.0
float fLastLipPollRT = -999.0
bool bWasInMenu = false
float fCombatEndPendingRT = -999.0
int iLastSeenWthrClass = -1
int iLastSeenWthrFID = 0
float fLastWeatherEvtRT = -999.0
int iLastTimePeriod = -1
bool bWasDarkPlace = false
float fLastEnvShiftRT = -999.0
bool bLastArrivedInterior = false
int iLastArrivedCellFID = 0
float fLastLocArrivedRT = -999.0
float fLocChangeDetectedRT = -999.0
string sEnvShiftKind = ""
bool bOnKillBusy = false
string sLastKillerRole = "player"
int iLastKillerFID = 0
int iLastKilledEnemyFID = 0
int iLastKilledEnemyRaceFID = 0
string sLastKilledEnemyFaction = ""
bool bLastKilledEnemyPA = false
int iLastKilledEnemyWeapFID = 0
bool bEnemyFactionsProbed = false
Faction kFacForged = None
Faction kFacRaider = None
Faction kFacGunner = None
Faction kFacTriggerman = None
Faction kFacCoA = None
Faction kFacBoS = None
Faction kFacSynth = None
Faction kFacInstitute = None
Faction kFacRailroad = None
Faction kFacMinutemen = None
Faction kFacScavenger = None
Faction kFacScavenger2 = None
Faction kFacSuperMutant = None
Faction kFacFeralGhoul = None

int iLastQuests = -1
int iLastLocks = -1
int iLastHacks = -1
int iLastBuilt = -1
int iLastCrafted = -1
int iLastMurders = -1
int iLastPockets = -1
int iLastTrespasses = -1
int iLastAddictions = -1
int iLastTotalKills = -1
int iLastKills = -1
Actor kTrackedEnemy1 = None
Actor kTrackedEnemy2 = None
Actor kLastKilledEnemy = None

int iTimerStartup = 1
int iTimerLoop = 2
int iTimerLipSync = 3
int iTimerLipFallback = 4
int iTimerItemGiven = 5
int iTimerLipFallback2 = 6
int iTimerPlayerPickup = 7
int iTimerPlayerGear = 8
int iTimerPlayerSwim = 9
int iTimerPlayerRads = 10
int iTimerPlayerDrop = 11
int iTimerPlayerSit = 12
int iTimerPlayerGetUp = 13
int iTimerPlayerSleep = 14
int iTimerPlayerLock = 15
int iTimerPlayerHack = 16
int iTimerPlayerMod = 17
int iTimerPlayerWait = 18
int iTimerLocArrived = 19
int iTimerCombatEnd = 20
int iTimerWeatherChanged = 21
int iTimerEnvShift = 22
int iTimerPlayerSneak = 23
int iTimerPlayerPA = 24
int iTimerPlayerEncumb = 25
int iTimerPlayerTrespass = 26
int iTimerPlayerRadio = 27
int iTimerLocCleared = 28
int iTimerPlayerFall = 29
int iTimerPlayerVert = 30
int iTimerPlayerCripple = 31

Sound LipTriggerCached = None
Keyword LipKw0Cached = None
Keyword LipKw1Cached = None
Keyword LipKw2Cached = None
Keyword LipKw3Cached = None
Keyword LipKwStopCached = None
Topic LipDynamicCached = None
Topic LipShortCached = None
Topic LipLongCached = None
Topic LipAltCached = None
Topic LipStopCached = None
Quest VoiceDriverQuestCached = None
bool bDedicatedVoiceDriverOn = false
int iLipSlotIndex = 0
int iLipPulseCount = 0
bool bAltLipSlot = false
bool bWasAILipSyncing = false
float fLastOurSayCallRT = -999.0
float fInGameBarkUntilRT = -999.0
float fLastLookAtRT = -999.0
float fLastLookAtStartRT = -999.0
float fLastLipEndRT = -999.0
float fLastExtCmdRT = -999.0

int Function GetTotalKillsCount()
    return Game.QueryStat("People Killed") + Game.QueryStat("Animals Killed") + Game.QueryStat("Creatures Killed") + Game.QueryStat("Robots Killed") + Game.QueryStat("Synths Killed") + Game.QueryStat("Turrets Killed")
EndFunction

int Function GetTotalCraftedCount()
    return Game.QueryStat("Weapons Improved") + Game.QueryStat("Armor Improved") + Game.QueryStat("Chems Crafted") + Game.QueryStat("Food Cooked")
EndFunction

int Function GetPlayerRads(Actor akPlayer)
    if akPlayer == None
        return 0
    endif
    if RadsAV == None
        RadsAV = Game.GetFormFromFile(0x000002E1, "Fallout4.esm") as ActorValue
    endif
    if RadsAV != None
        return akPlayer.GetValue(RadsAV) as int
    endif
    return 0
EndFunction

bool Function HasStoryAV(Actor akPlayer, Actor akComp, int aiFormID)
    ActorValue kAV = Game.GetFormFromFile(aiFormID, "Fallout4.esm") as ActorValue
    if kAV == None
        return false
    endif
    if akPlayer != None && akPlayer.GetValue(kAV) > 0.0
        return true
    endif
    if akComp != None && akComp.GetValue(kAV) > 0.0
        return true
    endif
    return false
EndFunction

string Function AppendFlag(string asList, string asFlag)
    if asList == ""
        return "\"" + asFlag + "\""
    endif
    return asList + ",\"" + asFlag + "\""
EndFunction

string Function BuildStoryFlagsJson(Actor akPlayer, Actor akComp)
    string sFlags = ""
    if HasStoryAV(akPlayer, akComp, 0x002488F1)
        sFlags = AppendFlag(sFlags, "min_concord")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488CA)
        sFlags = AppendFlag(sFlags, "nick_rescued")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488CC)
        sFlags = AppendFlag(sFlags, "kellogg_dead")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488CD)
        sFlags = AppendFlag(sFlags, "prydwen_arrived")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488CE)
        sFlags = AppendFlag(sFlags, "memory_den")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488D0)
        sFlags = AppendFlag(sFlags, "virgil_found")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488D1)
        sFlags = AppendFlag(sFlags, "courser_chip")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488D3)
        sFlags = AppendFlag(sFlags, "breached_institute")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488F4)
        sFlags = AppendFlag(sFlags, "castle_retaken")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488DA)
        sFlags = AppendFlag(sFlags, "joined_railroad")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488E1)
        sFlags = AppendFlag(sFlags, "joined_bos")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488E4)
        sFlags = AppendFlag(sFlags, "danse_synth")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488D4)
        sFlags = AppendFlag(sFlags, "institute_destroyed")
    endif
    if HasStoryAV(akPlayer, akComp, 0x002488F0)
        sFlags = AppendFlag(sFlags, "institute_wins")
    endif
    return "[" + sFlags + "]"
EndFunction

bool Function IsLucyRecruited()
    if GlobRecruited != None && GlobRecruited.GetValue() >= 0.5
        return true
    endif
    return false
EndFunction

bool Function IsLucyInWaitHereMode()
    if IsLucyRecruited() && GlobWaitMode != None && GlobWaitMode.GetValue() >= 0.5 && GlobWaitMode.GetValue() < 1.5
        if LucyRef != None && !LucyRef.IsInCombat()
            return true
        endif
    endif
    return false
EndFunction

Function RestoreLucyMovementRestraint(Actor akComp)
    if akComp == None
        return
    endif
    if IsLucyInWaitHereMode()
        akComp.SetRestrained(true)
    else
        akComp.SetRestrained(false)
    endif
EndFunction

Function EmitDiag(string asEv, string asSrc, string asAction, string asReason, float afSinceLast, bool abLucyTalking, bool abInCombat)
    float fNowD = Utility.GetCurrentRealTime()
    if asAction == "skipped" && asEv == "combat_taunt" && fLastDiagRT > 0.0 && fNowD >= fLastDiagRT && (fNowD - fLastDiagRT) < 4.0
        return
    endif
    fLastDiagRT = fNowD
    int iSinceMs = (afSinceLast * 1000.0) as int
    string sDiag = "{\"ev\":\"" + asEv + "\",\"src\":\"" + asSrc + "\",\"action\":\"" + asAction + "\",\"reason\":\"" + asReason + "\",\"since_ms\":" + iSinceMs + ",\"lucy_talking\":" + BoolToJson(abLucyTalking) + ",\"in_combat\":" + BoolToJson(abInCombat) + ",\"rt\":" + fNowD + "}"
    Debug.OpenUserLog("LucyCompanionBridge")
    Debug.TraceUser("LucyCompanionBridge", "[LUCY_DIAG] " + sDiag)
EndFunction

bool Function IsCompanionInSpeechRange(Actor akComp, Actor akPlayer, float afMaxDist)
    if akComp == None || akPlayer == None
        return false
    endif
    Cell kPCell = akPlayer.GetParentCell()
    Cell kCCell = akComp.GetParentCell()
    if kPCell != None && kCCell != None && kPCell != kCCell
        if kPCell.IsInterior() || kCCell.IsInterior()
            return false
        endif
        if akComp.GetWorldSpace() != akPlayer.GetWorldSpace()
            return false
        endif
    endif
    return akPlayer.GetDistance(akComp) <= afMaxDist
EndFunction

string Function GetSceneBlockingReason(Actor akComp, Actor akPlayer)
    if akComp == None || akPlayer == None
        return "null_actor"
    endif
    if akComp.IsInDialogueWithPlayer()
        return "lucy_in_dialogue"
    endif
    Actor kDT = akPlayer.GetDialogueTarget()
    if kDT != None && kDT.IsInDialogueWithPlayer()
        return "player_dialogue_target"
    endif
    bool bCombatNow = akPlayer.IsInCombat() || akComp.IsInCombat()
    if !bCombatNow && akPlayer.IsInScene() && akPlayer.IsTalking()
        return "player_scene_talking"
    endif
    return ""
EndFunction

bool Function IsActiveSceneBlockingSpeech(Actor akComp, Actor akPlayer)
    return GetSceneBlockingReason(akComp, akPlayer) != ""
EndFunction

bool Function IsVanillaDialogueActive(Actor akPlayer, Actor akComp)
    if akPlayer == None || akComp == None
        return false
    endif
    if IsActiveSceneBlockingSpeech(akComp, akPlayer)
        return true
    endif
    if akPlayer.IsInCombat() || akComp.IsInCombat()
        return false
    endif
    if akPlayer.IsTalking()
        return true
    endif
    return false
EndFunction

Function ClearCompanionLookAtIfActive(Actor akComp)
    if akComp != None
        RestoreLucyMovementRestraint(akComp)
        if fLastLookAtStartRT > 0.0
            akComp.ClearLookAt()
        endif
    endif
    fLastLookAtStartRT = -999.0
    fLastLookAtRT = -999.0
    bAltLipSlot = false
EndFunction

Function UpdateGentleSpeechLookAt(Actor akComp, Actor akPlayer)
    if akComp == None || akPlayer == None
        return
    endif
    if akComp.IsDead() || akComp.IsBleedingOut() || IsActiveSceneBlockingSpeech(akComp, akPlayer) || akComp.IsInCombat() || akPlayer.IsInCombat() || akComp.GetCombatState() != 0
        ClearCompanionLookAtIfActive(akComp)
        return
    endif
    if !IsCompanionInSpeechRange(akComp, akPlayer, 650.0) || akPlayer.IsSprinting()
        ClearCompanionLookAtIfActive(akComp)
        return
    endif
    RestoreLucyMovementRestraint(akComp)
    float fPlayerHeadingToComp = Math.Abs(akPlayer.GetHeadingAngle(akComp))
    float fAbsCompHeading = Math.Abs(akComp.GetHeadingAngle(akPlayer))
    float fNow = Utility.GetCurrentRealTime()
    if fAbsCompHeading <= 105.0 || fPlayerHeadingToComp <= 80.0
        if fLastLookAtStartRT <= 0.0 || fNow < fLastLookAtStartRT || (fNow - fLastLookAtStartRT) >= 4.0
            akComp.SetHeadTracking(true)
            akComp.SetLookAt(akPlayer, false)
            fLastLookAtStartRT = fNow
            fLastLookAtRT = fNow
        endif
    elseif fLastLookAtStartRT > 0.0
        akComp.ClearLookAt()
        fLastLookAtStartRT = -999.0
        fLastLookAtRT = -999.0
    endif
EndFunction

Function OrientCompanionToPlayer(Actor akComp, Actor akPlayer, bool abGentleAngle)
    UpdateGentleSpeechLookAt(akComp, akPlayer)
EndFunction

Function StopCompanionLipSync(Actor akComp, Actor akPlayer)
    bWasAILipSyncing = false
    bOurSayStarted = false
    bSayAckLoggedForCurrent = false
    iLipPulseCount = 0
    fInGameBarkUntilRT = -999.0
    CancelTimer(iTimerLipFallback)
    CancelTimer(iTimerLipFallback2)
    ClearCompanionLookAtIfActive(akComp)
    if akComp == None || akPlayer == None || akComp.IsDead() || akComp.IsBleedingOut() || IsActiveSceneBlockingSpeech(akComp, akPlayer)
        return
    endif
    if !IsCompanionInSpeechRange(akComp, akPlayer, 2200.0)
        return
    endif
    if LipStopCached == None
        LipStopCached = Game.GetFormFromFile(0x0008E4, "LucyCompanionFO4.esp") as Topic
    endif
    if LipStopCached != None
        akComp.Say(LipStopCached, None, false, None)
    endif
EndFunction

Function TriggerCompanionLipSync(Actor akComp, Actor akPlayer, bool abUseLongFallback, bool abAlreadyChecked = false)
    if akComp == None || akPlayer == None
        return
    endif
    if !abAlreadyChecked
        if akComp.IsDead() || akComp.IsBleedingOut() || IsActiveSceneBlockingSpeech(akComp, akPlayer)
            return
        endif
        if !IsCompanionInSpeechRange(akComp, akPlayer, 2200.0)
            return
        endif
        if akComp.IsTalking()
            return
        endif
    endif
    if LipDynamicCached == None
        LipDynamicCached = Game.GetFormFromFile(0x0008E0, "LucyCompanionFO4.esp") as Topic
    endif
    if LipShortCached == None
        LipShortCached = Game.GetFormFromFile(0x0008E1, "LucyCompanionFO4.esp") as Topic
    endif
    if LipLongCached == None
        LipLongCached = Game.GetFormFromFile(0x0008E2, "LucyCompanionFO4.esp") as Topic
    endif
    if LipAltCached == None
        LipAltCached = Game.GetFormFromFile(0x0008E3, "LucyCompanionFO4.esp") as Topic
    endif
    Topic kChosen = LipDynamicCached
    if iLipSlotIndex == 1 && LipShortCached != None
        kChosen = LipShortCached
    elseif iLipSlotIndex == 2 && LipLongCached != None
        kChosen = LipLongCached
    elseif iLipSlotIndex == 3 && LipAltCached != None
        kChosen = LipAltCached
    endif
    iLipSlotIndex += 1
    if iLipSlotIndex > 3
        iLipSlotIndex = 0
    endif
    if kChosen != None
        bOurSayStarted = true
        bSayAckLoggedForCurrent = false
        fLastOurSayCallRT = Utility.GetCurrentRealTime()
        iOurSaySeq += 1
        akComp.Say(kChosen, None, false, None)
        StartTimer(0.11, iTimerLipFallback)
        StartTimer(0.28, iTimerLipFallback2)
    endif
EndFunction

bool Function IsDedicatedVoiceDriverActive()
    if VoiceDriverQuestCached == None
        VoiceDriverQuestCached = Game.GetFormFromFile(0x000805, "LucyCompanionFO4.esp") as Quest
    endif
    if VoiceDriverQuestCached != None
        if !VoiceDriverQuestCached.IsRunning()
            VoiceDriverQuestCached.Start()
        endif
        bDedicatedVoiceDriverOn = VoiceDriverQuestCached.IsRunning()
        return bDedicatedVoiceDriverOn
    endif
    bDedicatedVoiceDriverOn = false
    return false
EndFunction

Function ScheduleLipSyncPulses()
    if IsDedicatedVoiceDriverActive()
        return
    endif
    if !bWasAILipSyncing && !bOurSayStarted
        StartTimer(0.08, iTimerLipSync)
    endif
EndFunction

Function RepairFalseAutoRecruitIfNeeded(Actor akPlayer)
    if akPlayer == None || LucyRef == None || GlobRecruited == None
        return
    endif
    if GlobRecruited.GetValue() >= 0.5 && !bHasGreetedAtV111
        bool bHasJournal = LucyJournalItem != None && akPlayer.GetItemCount(LucyJournalItem) > 0
        bool bHasSuit = Vault33SuitItem != None && akPlayer.GetItemCount(Vault33SuitItem) > 0
        if !bHasJournal && !bHasSuit && LucyRef.GetParentCell() != akPlayer.GetParentCell()
            GlobRecruited.SetValue(0.0)
            if GlobWaitMode != None
                GlobWaitMode.SetValue(1.0)
            endif
            LucyRef.SetRestrained(false)
            LucyRef.SetPlayerTeammate(false, false, false)
            MoveLucyToVault111Esplanade()
        endif
    endif
EndFunction

Function PollExternalCompanionCommands(Actor akPlayer)
    ; Sound.Play() in Fallout 4 XAudio2 allocates a non-zero async playback handle synchronously
    ; even when loose cmd_*.wav files do not exist on disk, causing false-positive command loops.
    return
EndFunction

Function PollAILipSync(Actor akPlayer, Actor akComp, bool abAllowTrigger = true)
    if akPlayer == None || akComp == None
        return
    endif
    PollExternalCompanionCommands(akPlayer)
    if akComp.IsDead() || akComp.IsBleedingOut() || IsActiveSceneBlockingSpeech(akComp, akPlayer) || Utility.IsInMenuMode()
        ClearCompanionLookAtIfActive(akComp)
        bWasAILipSyncing = false
        bOurSayStarted = false
        return
    endif
    if fLastLookAtStartRT > 0.0 && (akComp.IsInCombat() || akPlayer.IsInCombat() || akComp.GetCombatState() != 0)
        ClearCompanionLookAtIfActive(akComp)
    endif
    if !IsCompanionInSpeechRange(akComp, akPlayer, 2200.0)
        ClearCompanionLookAtIfActive(akComp)
        bWasAILipSyncing = false
        bOurSayStarted = false
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if akComp.IsTalking()
        ; Silent poll .fuz is 0.046s; real AI clauses are >= 0.5s. Require bOurSayStarted + [0.09s..2.40s] window so vanilla combat taunts never fake [LUCY_SAY_ACK]!
        if bOurSayStarted && fLastOurSayCallRT > 0.0 && fNow >= fLastOurSayCallRT
            float fElapsedSay = fNow - fLastOurSayCallRT
            if fElapsedSay >= 0.09 && (bWasAILipSyncing || fElapsedSay <= 2.40) && fElapsedSay < 15.0
                if !bSayAckLoggedForCurrent
                    bSayAckLoggedForCurrent = true
                    Debug.OpenUserLog("LucyCompanionBridge")
                    Debug.TraceUser("LucyCompanionBridge", "[LUCY_SAY_ACK] slot=" + iLipSlotIndex + " seq=" + iOurSaySeq + " rt=" + fNow)
                endif
                bWasAILipSyncing = true
                UpdateGentleSpeechLookAt(akComp, akPlayer)
            endif
        endif
        return
    endif
    ; Keep bOurSayStarted armed during FO4's async Say() startup window (< 0.28s) so PollAILipSync never re-calls Say() early!
    if bOurSayStarted && fLastOurSayCallRT > 0.0 && fNow >= fLastOurSayCallRT && (fNow - fLastOurSayCallRT) < 0.28
        return
    endif
    bOurSayStarted = false
    if bWasAILipSyncing
        bWasAILipSyncing = false
        bSayAckLoggedForCurrent = false
        fLastLipEndRT = fNow
    endif
    if !abAllowTrigger
        return
    endif
    if fLastLipEndRT > 0.0 && fNow >= fLastLipEndRT && (fNow - fLastLipEndRT) < 2.2
        TriggerCompanionLipSync(akComp, akPlayer, false, true)
        return
    endif
    ClearCompanionLookAtIfActive(akComp)
    TriggerCompanionLipSync(akComp, akPlayer, false, true)
EndFunction

Function ApplyEngineRuntimeINIFixes()
    Utility.SetINIBool("bAlwaysActive:General", true)
    Utility.SetINIBool("bPauseOnAltTab:General", false)
    Utility.SetINIBool("bInvalidateOlderFiles:Archive", true)
    Utility.SetINIBool("bEnableLogging:Papyrus", true)
    Utility.SetINIBool("bEnableTrace:Papyrus", true)
EndFunction

Function ApplyLucyCompanionKeywords()
    if LucyRef == None
        return
    endif
    Keyword kwStim = Game.GetFormFromFile(0x000AD52A, "Fallout4.esm") as Keyword
    if kwStim != None && !LucyRef.HasKeyword(kwStim)
        LucyRef.AddKeyword(kwStim)
    endif
    Keyword kwReady = Game.GetFormFromFile(0x001D03E1, "Fallout4.esm") as Keyword
    if kwReady != None && !LucyRef.HasKeyword(kwReady)
        LucyRef.AddKeyword(kwReady)
    endif
    Keyword kwVats = Game.GetFormFromFile(0x00123DD4, "Fallout4.esm") as Keyword
    if kwVats != None && !LucyRef.HasKeyword(kwVats)
        LucyRef.AddKeyword(kwVats)
    endif
    Keyword kwNoRicochet = Game.GetFormFromFile(0x002049E5, "Fallout4.esm") as Keyword
    if kwNoRicochet != None && !LucyRef.HasKeyword(kwNoRicochet)
        LucyRef.AddKeyword(kwNoRicochet)
    endif
    Keyword kwFaceFriendly = Game.GetFormFromFile(0x000C866F, "Fallout4.esm") as Keyword
    if kwFaceFriendly != None
        LucyRef.ChangeAnimFaceArchetype(kwFaceFriendly)
    endif
    LucyRef.SetAnimArchetypeFriendly()
    Actor kPlFF = Game.GetPlayer()
    Perk kNoFF = Game.GetFormFromFile(0x000881, "LucyCompanionFO4.esp") as Perk
    if kPlFF != None && kNoFF != None && !kPlFF.HasPerk(kNoFF)
        kPlFF.AddPerk(kNoFF, false)
    endif
    Perk kNoPlDmg = Game.GetFormFromFile(0x000882, "LucyCompanionFO4.esp") as Perk
    if kNoPlDmg != None && !LucyRef.HasPerk(kNoPlDmg)
        LucyRef.AddPerk(kNoPlDmg, false)
    endif
EndFunction

Event OnQuestInit()
    ApplyEngineRuntimeINIFixes()
    Debug.OpenUserLog("LucyCompanionBridge")
    IsDedicatedVoiceDriverActive()
    StartTimer(2.5, iTimerStartup)
EndEvent

Function EnsurePlayerItems()
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None
        return
    endif
    if CmdAskItem != None && kPlayer.GetItemCount(CmdAskItem) < 1
        kPlayer.AddItem(CmdAskItem, 1, true)
    endif
    if CmdFollowWaitItem != None && kPlayer.GetItemCount(CmdFollowWaitItem) < 1
        kPlayer.AddItem(CmdFollowWaitItem, 1, true)
    endif
    if CmdLoreItem != None && kPlayer.GetItemCount(CmdLoreItem) < 1
        kPlayer.AddItem(CmdLoreItem, 1, true)
    endif
    if CmdSummonItem != None && kPlayer.GetItemCount(CmdSummonItem) < 1
        kPlayer.AddItem(CmdSummonItem, 1, true)
    endif
    if CmdChatItem != None && kPlayer.GetItemCount(CmdChatItem) < 1
        kPlayer.AddItem(CmdChatItem, 1, true)
    endif
EndFunction

Function RegisterAllGameplayEvents(Actor akPlayer, Actor akComp)
    if akPlayer == None || akComp == None
        return
    endif
    if iSensorEventsVersion >= 200
        return
    endif
    AddInventoryEventFilter(None)
    RegisterForRemoteEvent(akComp, "OnItemAdded")
    RegisterForRemoteEvent(akComp, "OnItemEquipped")
    RegisterForRemoteEvent(akComp, "OnCombatStateChanged")
    RegisterForRemoteEvent(akComp, "OnKill")
    RegisterForRemoteEvent(akPlayer, "OnItemAdded")
    RegisterForRemoteEvent(akPlayer, "OnItemRemoved")
    RegisterForRemoteEvent(akPlayer, "OnItemEquipped")
    RegisterForRemoteEvent(akPlayer, "OnPlayerSwimming")
    RegisterForRemoteEvent(akPlayer, "OnSit")
    RegisterForRemoteEvent(akPlayer, "OnGetUp")
    RegisterForRemoteEvent(akPlayer, "OnCombatStateChanged")
    RegisterForRemoteEvent(akPlayer, "OnKill")
    RegisterForRemoteEvent(akPlayer, "OnEnterSneaking")
    RegisterForRemoteEvent(akPlayer, "OnPlayerFallLongDistance")
    RegisterForRemoteEvent(akPlayer, "OnPlayerEnterVertibird")
    RegisterForRemoteEvent(akPlayer, "OnCripple")
    RegisterForRadiationDamageEvent(akPlayer)
    RegisterForPlayerSleep()
    RegisterForPlayerWait()
    Weapon kInitWeap = akComp.GetEquippedWeapon()
    if kInitWeap != None
        iLastLucyWeapFID = kInitWeap.GetFormID()
    endif
    Weapon kInitPWeap = akPlayer.GetEquippedWeapon()
    if kInitPWeap != None
        iLastPlayerWeapFID = kInitPWeap.GetFormID()
    endif
    iLastPlayerRads = GetPlayerRads(akPlayer)
    iLastModsCrafted = GetTotalCraftedCount()
    iLastTotalKills = GetTotalKillsCount()
    fLastGameTime = Utility.GetCurrentGameTime()
    bWasInPowerArmor = akPlayer.IsInPowerArmor()
    bWasOverEncumbered = akPlayer.IsOverEncumbered()
    bWasTrespassing = akPlayer.IsTrespassing()
    bWasRadioOn = Game.IsPlayerRadioOn()
    if bWasRadioOn
        iLastRadioFreq = (Game.GetPlayerRadioFrequency() * 10.0) as int
    endif
    bRemoteEventsRegistered = true
    iSensorEventsVersion = 200
EndFunction

Function SyncTrackedStatsBaseline()
    iLastQuests = Game.QueryStat("Quests Completed")
    iLastLocks = Game.QueryStat("Locks Picked")
    iLastHacks = Game.QueryStat("Computers Hacked")
    iLastBuilt = Game.QueryStat("Objects Built")
    iLastCrafted = Game.QueryStat("Weapons Improved") + Game.QueryStat("Armor Improved")
    iLastMurders = Game.QueryStat("Murders")
    iLastPockets = Game.QueryStat("Pockets Picked")
    iLastTrespasses = Game.QueryStat("Trespasses")
    iLastAddictions = Game.QueryStat("Times Addicted")
    iLastTotalKills = GetTotalKillsCount()
    iLastModsCrafted = GetTotalCraftedCount()
    Actor kPl = Game.GetPlayer()
    if kPl != None && LucyRef != None
        RegisterAllGameplayEvents(kPl, LucyRef)
    endif
EndFunction

Event Actor.OnCombatStateChanged(Actor akSender, Actor akTarget, int aeCombatState)
    if aeCombatState != 0
        fLastCombatActivityRT = Utility.GetCurrentRealTime()
    endif
    if aeCombatState != 0 && LucyRef != None
        ClearCompanionLookAtIfActive(LucyRef)
    endif
    if akTarget != None && !akTarget.IsDead()
        if kTrackedEnemy1 == None || kTrackedEnemy1.IsDead()
            kTrackedEnemy1 = akTarget
        else
            kTrackedEnemy2 = akTarget
        endif
    endif
EndEvent

Function HandleOnKill(Actor akSender, Actor akVictim, float afNow)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None
        return
    endif
    if !IsLucyRecruited()
        EmitDiag("combat_kill", "OnKill", "skipped", "lucy_not_recruited", 0.0, false, kPlayer.IsInCombat())
        return
    endif
    string sSceneKillReason = GetSceneBlockingReason(LucyRef, kPlayer)
    if sSceneKillReason != ""
        EmitDiag("combat_kill", "OnKill", "skipped", "scene:" + sSceneKillReason, 0.0, LucyRef.IsTalking(), kPlayer.IsInCombat())
        return
    endif
    if akSender == kPlayer
        sLastKillerRole = "player"
        iLastKillerFID = 20
    elseif akSender == LucyRef
        sLastKillerRole = "lucy"
        iLastKillerFID = 0x00000820
    else
        return
    endif
    fLastCombatActivityRT = afNow
    kLastKilledEnemy = akVictim
    ActorBase kVicBase = akVictim.GetActorBase()
    if kVicBase != None
        iLastKilledEnemyFID = kVicBase.GetFormID()
    else
        iLastKilledEnemyFID = 0
    endif
    Race kVicRace = akVictim.GetRace()
    if kVicRace != None
        iLastKilledEnemyRaceFID = kVicRace.GetFormID()
    else
        iLastKilledEnemyRaceFID = 0
    endif
    sLastKilledEnemyFaction = DetectActorFactionTag(akVictim)
    bLastKilledEnemyPA = akVictim.IsInPowerArmor()
    Weapon kVicWeap = akVictim.GetEquippedWeapon()
    if kVicWeap != None
        iLastKilledEnemyWeapFID = kVicWeap.GetFormID()
    else
        iLastKilledEnemyWeapFID = 0
    endif
    float fNowEnd = Utility.GetCurrentRealTime()
    if fNowEnd >= afNow && (fNowEnd - afNow) > 4.0
        EmitDiag("combat_kill", "OnKill", "skipped", "papyrus_stale_4s", fNowEnd - afNow, LucyRef.IsTalking(), kPlayer.IsInCombat())
        return
    endif
    if fLastKillBarkRT > 0.0 && fNowEnd >= fLastKillBarkRT && (fNowEnd - fLastKillBarkRT) < 3.5
        EmitDiag("combat_kill", "OnKill", "skipped", "cooldown_3.5s", fNowEnd - fLastKillBarkRT, LucyRef.IsTalking(), kPlayer.IsInCombat())
        return
    endif
    fLastKillBarkRT = fNowEnd
    sLastEvSrc = "OnKill"
    fLastEvDetectRT = afNow
    EmitSnapshot("combat_kill")
EndFunction

Event Actor.OnKill(Actor akSender, Actor akVictim)
    if akSender == None || akVictim == None || bOnKillBusy
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    fLastCombatActivityRT = fNow
    if fLastKillBarkRT > 0.0 && fNow >= fLastKillBarkRT && (fNow - fLastKillBarkRT) < 3.5
        return
    endif
    if fLastCombatStartRT > 0.0 && fNow >= fLastCombatStartRT && (fNow - fLastCombatStartRT) < 1.5
        return
    endif
    bOnKillBusy = true
    HandleOnKill(akSender, akVictim, fNow)
    bOnKillBusy = false
EndEvent

Event Actor.OnEnterSneaking(Actor akSender)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != kPlayer || !IsLucyRecruited()
        return
    endif
    if kPlayer.IsInCombat() || Utility.IsInMenuMode()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerSneakRT || (fNow - fLastPlayerSneakRT) >= 30.0
        fLastPlayerSneakRT = fNow
        StartTimer(1.2, iTimerPlayerSneak)
    endif
EndEvent

Event Actor.OnPlayerFallLongDistance(Actor akSender, float afDamage)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != kPlayer || !IsLucyRecruited()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerFallRT || (fNow - fLastPlayerFallRT) >= 45.0
        fLastPlayerFallRT = fNow
        StartTimer(0.8, iTimerPlayerFall)
    endif
EndEvent

Event Actor.OnPlayerEnterVertibird(Actor akSender, ObjectReference akVertibird)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != kPlayer || !IsLucyRecruited()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerVertRT || (fNow - fLastPlayerVertRT) >= 60.0
        fLastPlayerVertRT = fNow
        StartTimer(1.5, iTimerPlayerVert)
    endif
EndEvent

Event Actor.OnCripple(Actor akSender, ActorValue akActorValue, bool abCrippled)
    if !abCrippled
        return
    endif
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != kPlayer || !IsLucyRecruited()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerCrippleRT || (fNow - fLastPlayerCrippleRT) >= 55.0
        fLastPlayerCrippleRT = fNow
        StartTimer(1.0, iTimerPlayerCripple)
    endif
EndEvent

Event ObjectReference.OnItemAdded(ObjectReference akSender, Form akBaseItem, int aiItemCount, ObjectReference akItemReference, ObjectReference akSourceContainer)
    if akBaseItem == None || akSender == None
        return
    endif
    if akBaseItem == CmdChatItem || akBaseItem == CmdAskItem || akBaseItem == CmdFollowWaitItem || akBaseItem == CmdLoreItem || akBaseItem == CmdSummonItem || akBaseItem == LucyJournalItem || akBaseItem == Vault33SuitItem
        return
    endif
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None
        return
    endif

    if akSender == (LucyRef as ObjectReference)
        if !IsLucyRecruited()
            return
        endif
        if akSourceContainer != None && akSourceContainer != (kPlayer as ObjectReference)
            return
        endif
        if (akBaseItem as Ammo) != None
            return
        endif
        string sKind = "item"
        if (akBaseItem as Weapon) != None
            sKind = "weapon"
        elseif (akBaseItem as Armor) != None
            sKind = "armor"
        elseif (akBaseItem as Potion) != None
            sKind = "aid"
        endif
        iLastGivenItemFID = akBaseItem.GetFormID()
        sLastGivenItemKind = sKind
        StartTimer(1.4, iTimerItemGiven)
        return
    endif

    if akSender == (kPlayer as ObjectReference)
        if !IsLucyRecruited()
            return
        endif
        float fNow = Utility.GetCurrentRealTime()
        int iFID = akBaseItem.GetFormID()
        if (akBaseItem as Book) != None
            if fNow < fLastPlayerPickupRT || (fNow - fLastPlayerPickupRT) >= 8.0
                fLastPlayerPickupRT = fNow
                iLastPlayerPickupFID = iFID
                sLastPlayerPickupKind = "magazine"
                StartTimer(1.4, iTimerPlayerPickup)
            endif
        elseif iFID >= 0x00178B51 && iFID <= 0x00178B64
            if fNow < fLastPlayerPickupRT || (fNow - fLastPlayerPickupRT) >= 8.0
                fLastPlayerPickupRT = fNow
                iLastPlayerPickupFID = iFID
                sLastPlayerPickupKind = "bobblehead"
                StartTimer(1.4, iTimerPlayerPickup)
            endif
        elseif (akBaseItem as Weapon) != None && !kPlayer.IsInCombat()
            if fNow < fLastPlayerPickupRT || (fNow - fLastPlayerPickupRT) >= 12.0
                fLastPlayerPickupRT = fNow
                iLastPlayerPickupFID = iFID
                sLastPlayerPickupKind = "weapon"
                StartTimer(1.4, iTimerPlayerPickup)
            endif
        elseif akSourceContainer == None && (akBaseItem as MiscObject) != None && !kPlayer.IsInCombat()
            if fNow < fLastPlayerPickupRT || (fNow - fLastPlayerPickupRT) >= 75.0
                fLastPlayerPickupRT = fNow
                iLastPlayerPickupFID = iFID
                sLastPlayerPickupKind = "item"
                StartTimer(1.4, iTimerPlayerPickup)
            endif
        endif
    endif
EndEvent

Event Actor.OnItemEquipped(Actor akSender, Form akBaseObject, ObjectReference akReference)
    if akBaseObject == None || akSender == None
        return
    endif
    if akBaseObject == CmdChatItem || akBaseObject == CmdAskItem || akBaseObject == CmdFollowWaitItem || akBaseObject == CmdLoreItem || akBaseObject == CmdSummonItem
        return
    endif
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || !IsLucyRecruited()
        return
    endif

    if akSender == LucyRef
        if (akBaseObject as Weapon) != None
            int iNewWFID = akBaseObject.GetFormID()
            if iNewWFID != iLastLucyWeapFID
                iLastLucyWeapFID = iNewWFID
                iLastGivenItemFID = iNewWFID
                sLastGivenItemKind = "weapon"
                StartTimer(1.4, iTimerItemGiven)
            endif
        elseif (akBaseObject as Armor) != None
            int iNewAFID = akBaseObject.GetFormID()
            if iNewAFID != iLastLucyArmorFID
                iLastLucyArmorFID = iNewAFID
                iLastGivenItemFID = iNewAFID
                sLastGivenItemKind = "armor"
                StartTimer(1.4, iTimerItemGiven)
            endif
        endif
        return
    endif

    if akSender == kPlayer
        float fNow = Utility.GetCurrentRealTime()
        float fMinCD = 25.0
        if kPlayer.IsInCombat()
            fMinCD = 60.0
        endif
        if (akBaseObject as Weapon) != None
            int iNewPWFID = akBaseObject.GetFormID()
            if iNewPWFID != iLastPlayerWeapFID && iNewPWFID != iLastPlayerPickupFID
                iLastPlayerWeapFID = iNewPWFID
                if fNow < fLastPlayerGearRT || (fNow - fLastPlayerGearRT) >= fMinCD
                    fLastPlayerGearRT = fNow
                    iLastPlayerGearFID = iNewPWFID
                    sLastPlayerGearKind = "weapon"
                    StartTimer(1.5, iTimerPlayerGear)
                endif
            endif
        elseif (akBaseObject as Armor) != None
            int iNewPAFID = akBaseObject.GetFormID()
            if iNewPAFID != iLastPlayerArmorFID
                iLastPlayerArmorFID = iNewPAFID
                if fNow < fLastPlayerGearRT || (fNow - fLastPlayerGearRT) >= 20.0
                    fLastPlayerGearRT = fNow
                    iLastPlayerGearFID = iNewPAFID
                    sLastPlayerGearKind = "armor"
                    StartTimer(1.5, iTimerPlayerGear)
                endif
            endif
        endif
    endif
EndEvent

Event Actor.OnPlayerSwimming(Actor akSender)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || !IsLucyRecruited()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerSwimRT || (fNow - fLastPlayerSwimRT) >= 65.0
        fLastPlayerSwimRT = fNow
        StartTimer(1.2, iTimerPlayerSwim)
    endif
EndEvent

Event OnRadiationDamage(ObjectReference akTarget, bool abIngested)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer != None
        RegisterForRadiationDamageEvent(kPlayer)
    endif
    if kPlayer == None || LucyRef == None || !IsLucyRecruited()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerRadsRT || (fNow - fLastPlayerRadsRT) >= 50.0
        fLastPlayerRadsRT = fNow
        StartTimer(1.2, iTimerPlayerRads)
    endif
EndEvent

Event ObjectReference.OnItemRemoved(ObjectReference akSender, Form akBaseItem, int aiItemCount, ObjectReference akItemReference, ObjectReference akDestContainer)
    if akBaseItem == None || akSender == None
        return
    endif
    if akBaseItem == CmdChatItem || akBaseItem == CmdAskItem || akBaseItem == CmdFollowWaitItem || akBaseItem == CmdLoreItem || akBaseItem == CmdSummonItem
        return
    endif
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != (kPlayer as ObjectReference)
        return
    endif
    if !IsLucyRecruited() || kPlayer.IsInCombat()
        return
    endif
    if akDestContainer != None || (akBaseItem as Ammo) != None || (akBaseItem as Potion) != None
        return
    endif
    if akItemReference != None
        float fNow = Utility.GetCurrentRealTime()
        if fNow < fLastPlayerDropRT || (fNow - fLastPlayerDropRT) >= 15.0
            fLastPlayerDropRT = fNow
            iLastDroppedItemFID = akBaseItem.GetFormID()
            StartTimer(1.4, iTimerPlayerDrop)
        endif
    endif
EndEvent

Event Actor.OnSit(Actor akSender, ObjectReference akFurniture)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != kPlayer || akFurniture == None
        return
    endif
    if !IsLucyRecruited() || kPlayer.IsInCombat()
        return
    endif
    Form kBaseFurn = akFurniture.GetBaseObject()
    if kBaseFurn != None
        iLastFurnitureFID = kBaseFurn.GetFormID()
    endif
    iSitModsBaseline = GetTotalCraftedCount()
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastPlayerSitRT || (fNow - fLastPlayerSitRT) >= 25.0
        fLastPlayerSitRT = fNow
        StartTimer(1.8, iTimerPlayerSit)
    endif
EndEvent

Event Actor.OnGetUp(Actor akSender, ObjectReference akFurniture)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || akSender != kPlayer
        return
    endif
    if !IsLucyRecruited() || kPlayer.IsInCombat()
        return
    endif
    if akFurniture != None
        Form kBaseFurn = akFurniture.GetBaseObject()
        if kBaseFurn != None
            iLastFurnitureFID = kBaseFurn.GetFormID()
        endif
    endif
    int iModsNow = GetTotalCraftedCount()
    float fNow = Utility.GetCurrentRealTime()
    if iModsNow > iSitModsBaseline || (iLastModsCrafted >= 0 && iModsNow > iLastModsCrafted)
        iLastModsCrafted = iModsNow
        iSitModsBaseline = iModsNow
        if fNow < fLastPlayerModRT || (fNow - fLastPlayerModRT) >= 15.0
            fLastPlayerModRT = fNow
            StartTimer(1.2, iTimerPlayerMod)
        endif
    elseif fNow < fLastPlayerGetUpRT || (fNow - fLastPlayerGetUpRT) >= 40.0
        fLastPlayerGetUpRT = fNow
        StartTimer(1.4, iTimerPlayerGetUp)
    endif
EndEvent

Event OnPlayerSleepStop(bool abInterrupted, ObjectReference akBed)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || !IsLucyRecruited()
        return
    endif
    if akBed != None
        Form kBaseBed = akBed.GetBaseObject()
        if kBaseBed != None
            iLastFurnitureFID = kBaseBed.GetFormID()
        endif
    endif
    float fNow = Utility.GetCurrentRealTime()
    fLastPlayerSleepRT = fNow
    float fNowGT = Utility.GetCurrentGameTime()
    if fLastGameTime > 0.0 && fNowGT > fLastGameTime
        int iHrs = ((fNowGT - fLastGameTime) * 24.0 + 0.5) as int
        if iHrs < 1
            iHrs = 1
        endif
        iLastSleepWaitHours = iHrs
    else
        iLastSleepWaitHours = 6
    endif
    fLastGameTime = fNowGT
    StartTimer(1.5, iTimerPlayerSleep)
EndEvent

Event OnPlayerWaitStop(bool abInterrupted)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None || LucyRef == None || !IsLucyRecruited()
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    fLastPlayerWaitRT = fNow
    float fNowGT = Utility.GetCurrentGameTime()
    if fLastGameTime > 0.0 && fNowGT > fLastGameTime
        int iHrs = ((fNowGT - fLastGameTime) * 24.0 + 0.5) as int
        if iHrs < 1
            iHrs = 1
        endif
        iLastSleepWaitHours = iHrs
    else
        iLastSleepWaitHours = 3
    endif
    fLastGameTime = fNowGT
    StartTimer(1.4, iTimerPlayerWait)
EndEvent

bool Function IsPlayerAtOrInVault111(Actor akPlayer)
    if akPlayer == None
        return false
    endif
    Cell kCell = akPlayer.GetParentCell()
    if kCell != None
        int iCellID = kCell.GetFormID()
        if iCellID == 0x000016D8 || iCellID == 0x00001F89
            return true
        endif
    endif
    Location kLoc = akPlayer.GetCurrentLocation()
    if kLoc != None && kLoc.GetFormID() == 0x00018E3A
        return true
    endif
    WorldSpace kWS = akPlayer.GetWorldSpace()
    if kWS != None && kWS.GetFormID() == 0x000A7FF4
        return true
    endif
    if Vault111ExitMarkerRef != None && akPlayer.GetWorldSpace() == Vault111ExitMarkerRef.GetWorldSpace()
        if akPlayer.GetDistance(Vault111ExitMarkerRef) <= 3500.0
            return true
        endif
    endif
    return false
EndFunction

Function MoveLucyInFrontOfPlayer(Actor akPlayer)
    if LucyRef == None || akPlayer == None
        return
    endif
    if LucyRef.IsDisabled()
        LucyRef.Enable(false)
    endif
    if LucyRef.IsDead()
        LucyRef.Resurrect()
    endif
    LucyRef.SetEssential(true)
    LucyRef.SetProtected(true)
    LucyRef.IgnoreFriendlyHits(true)
    ApplyLucyCompanionKeywords()
    LucyRef.SetPlayerTeammate(false, false, false)
    if GlobWaitMode != None
        GlobWaitMode.SetValue(1.0)
    endif
    if LucyJournalItem != None && LucyRef.GetItemCount(LucyJournalItem) < 1
        LucyRef.AddItem(LucyJournalItem, 1, true)
    endif
    float fAng = akPlayer.GetAngleZ()
    LucyRef.MoveTo(akPlayer, 165.0 * Math.Sin(fAng), 165.0 * Math.Cos(fAng), 0.0, false)
    float fFaceAng = fAng + 180.0
    if fFaceAng >= 360.0
        fFaceAng -= 360.0
    endif
    LucyRef.SetAngle(0.0, 0.0, fFaceAng)
    if LucyRef.GetParentCell() == akPlayer.GetParentCell() && LucyRef.Is3DLoaded()
        LucyRef.MoveToNearestNavmeshLocation()
    endif
    LucyRef.EvaluatePackage()
EndFunction

Function MoveLucyToVault111Esplanade()
    if LucyRef == None
        return
    endif
    if LucyRef.IsDisabled()
        LucyRef.Enable(false)
    endif
    if LucyRef.IsDead()
        LucyRef.Resurrect()
    endif
    LucyRef.SetEssential(true)
    LucyRef.SetProtected(true)
    LucyRef.IgnoreFriendlyHits(true)
    ApplyLucyCompanionKeywords()
    LucyRef.SetPlayerTeammate(false, false, false)
    if GlobWaitMode != None
        GlobWaitMode.SetValue(1.0)
    endif
    if LucyJournalItem != None && LucyRef.GetItemCount(LucyJournalItem) < 1
        LucyRef.AddItem(LucyJournalItem, 1, true)
    endif
    if Vault111ExitMarkerRef != None
        LucyRef.MoveTo(Vault111ExitMarkerRef, 160.0, 410.0, -35.0, false)
        LucyRef.SetAngle(0.0, 0.0, 200.0)
        Actor kPl = Game.GetPlayer()
        if kPl != None && LucyRef.GetParentCell() == kPl.GetParentCell() && LucyRef.Is3DLoaded()
            LucyRef.MoveToNearestNavmeshLocation()
        endif
    endif
    LucyRef.EvaluatePackage()
EndFunction

Function InitializeCompanionV3()
    bCompanionSystemV3 = true
    bCompanionSystemV4 = true
    bCompanionSystemV5 = true
    bCompanionSystemV6 = true
    bCompanionSystemV7 = true
    bCompanionSystemV8 = true
    bCompanionSystemV9 = true
    bRecruitDeclined = false
    bHasGreetedAtV111 = false
    SyncTrackedStatsBaseline()
    if GlobAffinity != None && GlobAffinity.GetValue() <= 0.0
        GlobAffinity.SetValue(250.0)
    endif
    if GlobRecruited != None
        GlobRecruited.SetValue(0.0)
    endif
    if GlobWaitMode != None
        GlobWaitMode.SetValue(1.0)
    endif
    EnsurePlayerItems()
    MoveLucyToVault111Esplanade()
    Debug.Notification("[Vault 33 Signal: Lucy MacLean is waiting at the Vault 111 exterior overlook]")
EndFunction

Function SetupLucyActor(bool abForceMove)
    if LucyRef == None
        return
    endif
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None
        return
    endif
    if LucyRef.IsDisabled()
        LucyRef.Enable(false)
    endif
    LucyRef.SetAlpha(1.0, false)
    if !bFaceRefreshedV2 && LucyRef.Is3DLoaded()
        bFaceRefreshedV2 = true
    endif
    if LucyRef.IsDead()
        LucyRef.Resurrect()
    endif
    LucyRef.SetEssential(true)
    LucyRef.SetProtected(true)
    LucyRef.IgnoreFriendlyHits(true)
    ApplyLucyCompanionKeywords()
    if LucyRef.GetCombatTarget() == kPlayer || LucyRef.IsHostileToActor(kPlayer)
        LucyRef.StopCombat()
        LucyRef.StopCombatAlarm()
    endif

    if !IsLucyRecruited()
        LucyRef.SetRestrained(false)
        LucyRef.SetPlayerTeammate(false, false, false)
        if GlobWaitMode != None && GlobWaitMode.GetValue() < 0.5
            GlobWaitMode.SetValue(1.0)
        endif
        LucyRef.EvaluatePackage()
        return
    endif

    if !LucyRef.IsPlayerTeammate()
        LucyRef.SetPlayerTeammate(true, true, true)
    endif
    LucyRef.SetNotShowOnStealthMeter(true)
    LucyRef.AllowBleedoutDialogue(true)

    float fWaitMode = 0.0
    if GlobWaitMode != None
        fWaitMode = GlobWaitMode.GetValue()
    endif
    bool bInCombat = LucyRef.IsInCombat() || kPlayer.IsInCombat()

    if fWaitMode >= 1.5
        ; Mode 2.0: Waiting at Sanctuary Hills (0x0001CA7E CodsworthTalkMarker)
        LucyRef.SetRestrained(false)
        ObjectReference kSancMarker = Game.GetFormFromFile(0x0001CA7E, "Fallout4.esm") as ObjectReference
        if kSancMarker != None && LucyRef.GetDistance(kSancMarker) > 1400.0
            if abForceMove || kPlayer.GetDistance(LucyRef) > 1800.0 || kPlayer.GetDistance(kSancMarker) < 3500.0 || LucyRef.GetParentCell() != kPlayer.GetParentCell()
                LucyRef.MoveTo(kSancMarker, 80.0, 80.0, 0.0, false)
                if LucyRef.Is3DLoaded()
                    LucyRef.MoveToNearestNavmeshLocation()
                endif
            endif
        endif
        LucyRef.EvaluatePackage()
        return
    elseif fWaitMode >= 0.5
        ; Mode 1.0: Waiting Here — lock movement out of combat so she never follows until ordered
        if bInCombat
            LucyRef.SetRestrained(false)
        else
            LucyRef.SetRestrained(true)
        endif
        return
    endif

    ; Mode 0.0: Following Player (keep temporary speech restraint if currently talking to player)
    float fNowRestr = Utility.GetCurrentRealTime()
    bool bSpeechRestrained = bWasAILipSyncing || (fLastLipEndRT > 0.0 && fNowRestr >= fLastLipEndRT && (fNowRestr - fLastLipEndRT) < 1.5)
    if !bSpeechRestrained || bInCombat
        LucyRef.SetRestrained(false)
    endif
    Cell kPlCell = kPlayer.GetParentCell()
    Cell kLcCell = LucyRef.GetParentCell()
    bool bDiffSpace = false
    if kPlCell != None && kLcCell != None && kPlCell != kLcCell
        if kPlCell.IsInterior() || kLcCell.IsInterior()
            bDiffSpace = true
        elseif LucyRef.GetWorldSpace() != kPlayer.GetWorldSpace()
            bDiffSpace = true
        endif
    elseif kPlCell != None && kLcCell == None
        bDiffSpace = true
    endif
    bool bFarStuck = !bInCombat && !bDiffSpace && kPlayer.GetDistance(LucyRef) > 6500.0
    if abForceMove || bDiffSpace || bFarStuck
        LucyRef.SetRestrained(false)
        float fAng = kPlayer.GetAngleZ()
        float fDistOff = -200.0
        if abForceMove
            fDistOff = 150.0
        endif
        float fOffX = fDistOff * Math.Sin(fAng)
        float fOffY = fDistOff * Math.Cos(fAng)
        LucyRef.MoveTo(kPlayer, fOffX, fOffY, 0.0, false)
        if LucyRef.Is3DLoaded()
            LucyRef.MoveToNearestNavmeshLocation()
        endif
        LucyRef.EvaluatePackage()
    endif
EndFunction

Function ChangeAffinity(float afDelta, string asReasonHud, string asEventType)
    if GlobAffinity == None || !IsLucyRecruited()
        return
    endif
    float fCur = GlobAffinity.GetValue()
    float fNew = fCur + afDelta
    if fNew < 0.0
        fNew = 0.0
    elseif fNew > 1000.0
        fNew = 1000.0
    endif
    GlobAffinity.SetValue(fNew)
    int iNew = fNew as int
    Debug.Notification(asReasonHud + " [Affinity: " + iNew + "/1000]")

    Actor kPlayer = Game.GetPlayer()
    if fNew >= 1000.0 && !bPerkGranted
        bPerkGranted = true
        bTier750Reached = true
        bTier500Reached = true
        if kPlayer != None && CompLucyPerk != None && !kPlayer.HasPerk(CompLucyPerk)
            kPlayer.AddPerk(CompLucyPerk, false)
        endif
        TriggerSnapshot("affinity_max_perk")
        if MesgPerkUnlocked != None
            MesgPerkUnlocked.Show()
        endif
        return
    elseif fNew >= 750.0 && !bTier750Reached
        bTier750Reached = true
        Debug.Notification("[Lucy MacLean now considers you her Confidant in the Commonwealth (750/1000)]")
    elseif fNew >= 500.0 && !bTier500Reached
        bTier500Reached = true
        Debug.Notification("[Lucy MacLean now considers you a True Vault 33 Friend (500/1000)]")
    endif

    if asEventType == "affinity_like" || asEventType == "affinity_dislike"
        float fNow = Utility.GetCurrentRealTime()
        if fNow >= fLastAffinityBarkRT && (fNow - fLastAffinityBarkRT) < 35.0
            return
        endif
        fLastAffinityBarkRT = fNow
    endif

    TriggerSnapshot(asEventType)
EndFunction

Function CheckTrackedStatsForAffinity()
    if !IsLucyRecruited()
        return
    endif
    if iLastQuests < 0
        SyncTrackedStatsBaseline()
        return
    endif

    int iCurMurders = Game.QueryStat("Murders")
    if iCurMurders > iLastMurders
        iLastMurders = iCurMurders
        Actor kPlMur = Game.GetPlayer()
        bool bCombatMur = (kPlMur != None && kPlMur.IsInCombat()) || (LucyRef != None && LucyRef.IsInCombat()) || bWasInCombat
        float fNowMur = Utility.GetCurrentRealTime()
        bool bRecentFightMur = fLastCombatActivityRT > 0.0 && fNowMur >= fLastCombatActivityRT && (fNowMur - fLastCombatActivityRT) < 8.0
        if !bCombatMur && !bRecentFightMur
            ChangeAffinity(-80.0, "Lucy hated that cold-blooded murder! (-80)", "affinity_hate")
            return
        endif
    endif

    int iCurPockets = Game.QueryStat("Pockets Picked")
    if iCurPockets > iLastPockets
        iLastPockets = iCurPockets
        ChangeAffinity(-25.0, "Lucy disliked you stealing from others (-25)", "affinity_dislike")
        return
    endif

    int iCurTrespasses = Game.QueryStat("Trespasses")
    if iCurTrespasses > iLastTrespasses
        iLastTrespasses = iCurTrespasses
        ChangeAffinity(-20.0, "Lucy disliked that trespassing (-20)", "affinity_dislike")
        return
    endif

    int iCurAddictions = Game.QueryStat("Times Addicted")
    if iCurAddictions > iLastAddictions
        iLastAddictions = iCurAddictions
        ChangeAffinity(-30.0, "Lucy is worried about your chem addiction (-30)", "affinity_dislike")
        return
    endif

    int iCurQuests = Game.QueryStat("Quests Completed")
    if iCurQuests > iLastQuests
        iLastQuests = iCurQuests
        ChangeAffinity(45.0, "Lucy loved that you helped people in the Commonwealth! (+45)", "affinity_love")
        return
    endif

    int iCurHacks = Game.QueryStat("Computers Hacked")
    if iCurHacks > iLastHacks
        iLastHacks = iCurHacks
        ChangeAffinity(20.0, "Lucy liked your terminal hacking skills (+20)", "affinity_like")
        float fNowHk = Utility.GetCurrentRealTime()
        if fNowHk < fLastPlayerHackRT || (fNowHk - fLastPlayerHackRT) >= 12.0
            fLastPlayerHackRT = fNowHk
            StartTimer(1.0, iTimerPlayerHack)
        endif
        return
    endif

    int iCurLocks = Game.QueryStat("Locks Picked")
    if iCurLocks > iLastLocks
        iLastLocks = iCurLocks
        ChangeAffinity(15.0, "Lucy liked your resourcefulness with that lock (+15)", "affinity_like")
        float fNowLk = Utility.GetCurrentRealTime()
        if fNowLk < fLastPlayerLockRT || (fNowLk - fLastPlayerLockRT) >= 12.0
            fLastPlayerLockRT = fNowLk
            StartTimer(1.0, iTimerPlayerLock)
        endif
        return
    endif

    int iCurCrafted = Game.QueryStat("Weapons Improved") + Game.QueryStat("Armor Improved")
    if iCurCrafted > iLastCrafted
        iLastCrafted = iCurCrafted
        ChangeAffinity(15.0, "Lucy liked that you maintained your gear (+15)", "affinity_like")
        float fNowMd = Utility.GetCurrentRealTime()
        if fNowMd < fLastPlayerModRT || (fNowMd - fLastPlayerModRT) >= 15.0
            fLastPlayerModRT = fNowMd
            StartTimer(1.0, iTimerPlayerMod)
        endif
        return
    endif

    int iCurBuilt = Game.QueryStat("Objects Built")
    if iCurBuilt >= iLastBuilt + 3
        iLastBuilt = iCurBuilt
        ChangeAffinity(15.0, "Lucy liked that you are rebuilding the settlement (+15)", "affinity_like")
        return
    endif
EndFunction

Function RecruitLucy()
    Actor kPlayer = Game.GetPlayer()
    if GlobRecruited != None
        GlobRecruited.SetValue(1.0)
    endif
    if GlobWaitMode != None
        GlobWaitMode.SetValue(0.0)
    endif
    if GlobAffinity != None && GlobAffinity.GetValue() <= 0.0
        GlobAffinity.SetValue(250.0)
    endif
    SyncTrackedStatsBaseline()
    EnsurePlayerItems()
    if kPlayer != None
        if LucyJournalItem != None && kPlayer.GetItemCount(LucyJournalItem) < 1
            kPlayer.AddItem(LucyJournalItem, 1, false)
        endif
        if Vault33SuitItem != None && kPlayer.GetItemCount(Vault33SuitItem) < 1
            kPlayer.AddItem(Vault33SuitItem, 1, false)
        endif
    endif
    SetupLucyActor(false)
    int iAff = 250
    if GlobAffinity != None
        iAff = GlobAffinity.GetValue() as int
    endif
    Debug.Notification("[Lucy MacLean is now your companion! (Affinity: " + iAff + "/1000) | Press E on her or F8 to chat]")
    TriggerSnapshot("recruited")
EndFunction

Function CommandDismissLucy()
    if GlobRecruited != None
        GlobRecruited.SetValue(0.0)
    endif
    if GlobWaitMode != None
        GlobWaitMode.SetValue(1.0)
    endif
    MoveLucyToVault111Esplanade()
    Debug.Notification("[Lucy MacLean has returned to her camp at the Vault 111 exterior overlook]")
    TriggerSnapshot("dismissed")
EndFunction

Function NotifyLucyEnteredBleedout()
    bWasBleedingOut = true
    iHeartbeatCounter = 0
    float fNow = Utility.GetCurrentRealTime()
    if fNow < fLastHurtRT || (fNow - fLastHurtRT) >= 45.0
        fLastHurtRT = fNow
        EmitSnapshot("companion_hurt")
    endif
EndFunction

Function OnLucyBleedoutActivated()
    if LucyRef == None
        return
    endif
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None
        return
    endif
    Utility.Wait(1.5)
    if !LucyRef.IsBleedingOut()
        bWasBleedingOut = false
        ChangeAffinity(15.0, "Lucy appreciated that you revived her with a Stimpak! (+15)", "companion_recovered")
        return
    endif
    Potion kStimpak = Game.GetFormFromFile(0x00023736, "Fallout4.esm") as Potion
    if kStimpak != None && kPlayer.GetItemCount(kStimpak) > 0
        kPlayer.RemoveItem(kStimpak, 1, false, None)
        LucyRef.ResetHealthAndLimbs()
        LucyRef.RestoreValue(Game.GetHealthAV(), 9999.0)
        LucyRef.EvaluatePackage()
        bWasBleedingOut = false
        ChangeAffinity(15.0, "Lucy appreciated that you revived her with a Stimpak! (+15)", "companion_recovered")
    else
        Debug.Notification("[You need a Stimpak to revive Lucy MacLean]")
    endif
EndFunction

Function OnLucyActivated()
    ApplyEngineRuntimeINIFixes()
    if LucyRef == None
        return
    endif
    if !IsLucyRecruited()
        if !bHasGreetedAtV111
            bHasGreetedAtV111 = true
            EmitSnapshot("v111_greeting")
        endif
        if MesgRecruitMenu == None
            RecruitLucy()
            return
        endif
        int iChoice = MesgRecruitMenu.Show()
        if iChoice == 0
            RecruitLucy()
        elseif iChoice == 1
            if MesgStoryIntro != None
                TriggerSnapshot("story_intro")
                int iStoryChoice = MesgStoryIntro.Show()
                if iStoryChoice == 0
                    RecruitLucy()
                else
                    bRecruitDeclined = true
                    MoveLucyToVault111Esplanade()
                    Debug.Notification("[Lucy MacLean will wait for you at the Vault 111 exterior overlook]")
                    TriggerSnapshot("recruit_declined")
                endif
            else
                RecruitLucy()
            endif
        else
            bRecruitDeclined = true
            MoveLucyToVault111Esplanade()
            Debug.Notification("[Lucy MacLean will wait for you at the Vault 111 exterior overlook]")
            TriggerSnapshot("recruit_declined")
        endif
        return
    endif

    if MesgCompanionMenu == None
        CommandAskWhatDoYouThink()
        return
    endif
    float fAff = 250.0
    if GlobAffinity != None
        fAff = GlobAffinity.GetValue()
    endif
    int iBtn = MesgCompanionMenu.Show(fAff)
    if iBtn == 0
        CommandOpenInGameChat()
    elseif iBtn == 1
        CommandAskWhatDoYouThink()
    elseif iBtn == 2
        CommandTellLoreStory()
    elseif iBtn == 3
        LucyRef.OpenInventory(true)
    elseif iBtn == 4
        CommandToggleFollowWait()
    elseif iBtn == 5
        if MesgAffinityStatus != None
            MesgAffinityStatus.Show(fAff)
        endif
    elseif iBtn == 6
        CommandSendToSanctuary(false)
    elseif iBtn == 7
        CommandDismissLucy()
    endif
EndFunction

Event OnTimer(int aiTimerID)
    if !bCompanionSystemV7 || !bCompanionSystemV8 || !bCompanionSystemV9 || !bCompanionSystemV10
        ApplyEngineRuntimeINIFixes()
        Debug.OpenUserLog("LucyCompanionBridge")
        LipTriggerCached = None
        LipKw0Cached = None
        LipKw1Cached = None
        LipKw2Cached = None
        LipKw3Cached = None
        LipKwStopCached = None
        LipDynamicCached = None
        LipShortCached = None
        LipLongCached = None
        LipAltCached = None
        LipStopCached = None
        bWasAILipSyncing = false
        bOurSayStarted = false
        bSayAckLoggedForCurrent = false
        fInGameBarkUntilRT = -999.0
        iLipPulseCount = 0
        fLastTelemetrySyncRT = -999.0
        bHasCachedWorldMeta = false
        Actor kPlMig = Game.GetPlayer()
        RepairFalseAutoRecruitIfNeeded(kPlMig)
        ApplyLucyCompanionKeywords()
        if kPlMig != None && LucyRef != None
            RegisterAllGameplayEvents(kPlMig, LucyRef)
        endif
        if LucyRef != None
            if LucyRef.IsDisabled()
                LucyRef.Enable(false)
            endif
            LucyRef.SetAlpha(1.0, false)
            if !IsLucyRecruited()
                MoveLucyToVault111Esplanade()
            endif
        endif
        bCompanionSystemV7 = true
        bCompanionSystemV8 = true
        bCompanionSystemV9 = true
        bCompanionSystemV10 = true
        if !IsDedicatedVoiceDriverActive()
            StartTimer(0.15, iTimerLipSync)
        endif
    endif

    if aiTimerID == iTimerLipSync
        Actor kPlayerL = Game.GetPlayer()
        if kPlayerL != None && LucyRef != None
            RepairFalseAutoRecruitIfNeeded(kPlayerL)
            if IsLucyRecruited() && IsCompanionInSpeechRange(LucyRef, kPlayerL, 2200.0)
                PollAILipSync(kPlayerL, LucyRef, true)
            else
                ClearCompanionLookAtIfActive(LucyRef)
                bWasAILipSyncing = false
                bOurSayStarted = false
            endif
        endif
        float fNowLipT = Utility.GetCurrentRealTime()
        fLastLipPollRT = fNowLipT
        bool bMenuLip = Utility.IsInMenuMode()
        if bMenuLip
            bWasInMenu = true
        elseif bWasInMenu
            bWasInMenu = false
            EmitSnapshot("telemetry_sync")
        endif
        if IsLucyRecruited() && kPlayerL != None && LucyRef != None && IsCompanionInSpeechRange(LucyRef, kPlayerL, 2200.0) && !IsDedicatedVoiceDriverActive()
            if bWasAILipSyncing || bOurSayStarted
                StartTimer(0.10, iTimerLipSync)
            elseif fLastSnapshotEmitRT > 0.0 && fNowLipT >= fLastSnapshotEmitRT && (fNowLipT - fLastSnapshotEmitRT) < 15.0
                StartTimer(0.12, iTimerLipSync)
            else
                StartTimer(0.18, iTimerLipSync)
            endif
        endif
        return
    elseif aiTimerID == iTimerLipFallback || aiTimerID == iTimerLipFallback2
        Actor kPlayerF = Game.GetPlayer()
        if kPlayerF != None && LucyRef != None && LucyRef.IsTalking()
            float fNowF = Utility.GetCurrentRealTime()
            if bOurSayStarted && !bSayAckLoggedForCurrent && fLastOurSayCallRT > 0.0 && fNowF >= fLastOurSayCallRT
                float fElF = fNowF - fLastOurSayCallRT
                if fElF >= 0.09 && fElF < 15.0
                    bSayAckLoggedForCurrent = true
                    bWasAILipSyncing = true
                    Debug.OpenUserLog("LucyCompanionBridge")
                    Debug.TraceUser("LucyCompanionBridge", "[LUCY_SAY_ACK] slot=" + iLipSlotIndex + " seq=" + iOurSaySeq + " rt=" + fNowF)
                endif
            endif
        endif
        return
    elseif aiTimerID == iTimerItemGiven
        Actor kPlayerG = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerG, LucyRef)
            StartTimer(1.5, iTimerItemGiven)
        elseif iLastGivenItemFID != 0
            iHeartbeatCounter = 0
            EmitSnapshot("companion_item_given")
        endif
        return
    elseif aiTimerID == iTimerPlayerPickup
        Actor kPlayerP = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerP, LucyRef)
            StartTimer(1.0, iTimerPlayerPickup)
        elseif iLastPlayerPickupFID != 0
            iHeartbeatCounter = 0
            EmitSnapshot("player_pickup")
        endif
        return
    elseif aiTimerID == iTimerPlayerGear
        Actor kPlayerE = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerE, LucyRef)
            StartTimer(1.2, iTimerPlayerGear)
        elseif iLastPlayerGearFID != 0
            iHeartbeatCounter = 0
            EmitSnapshot("player_gear_changed")
        endif
        return
    elseif aiTimerID == iTimerPlayerSwim
        Actor kPlayerS = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerS, LucyRef)
            StartTimer(1.5, iTimerPlayerSwim)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_swimming")
        endif
        return
    elseif aiTimerID == iTimerPlayerRads
        Actor kPlayerR = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerR, LucyRef)
            StartTimer(1.5, iTimerPlayerRads)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_rads")
        endif
        return
    elseif aiTimerID == iTimerPlayerDrop
        Actor kPlayerDr = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerDr, LucyRef)
            StartTimer(1.5, iTimerPlayerDrop)
        elseif iLastDroppedItemFID != 0
            iHeartbeatCounter = 0
            EmitSnapshot("player_drop_item")
        endif
        return
    elseif aiTimerID == iTimerPlayerSit
        Actor kPlayerSt = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerSt, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("player_sit_furniture")
        endif
        return
    elseif aiTimerID == iTimerPlayerGetUp
        Actor kPlayerGu = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerGu, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("player_get_up")
        endif
        return
    elseif aiTimerID == iTimerPlayerSleep
        Actor kPlayerSl = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerSl, LucyRef)
            StartTimer(1.5, iTimerPlayerSleep)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_sleep")
        endif
        return
    elseif aiTimerID == iTimerPlayerWait
        Actor kPlayerWt = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerWt, LucyRef)
            StartTimer(1.5, iTimerPlayerWait)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_wait")
        endif
        return
    elseif aiTimerID == iTimerPlayerLock
        Actor kPlayerLk = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerLk, LucyRef)
            StartTimer(1.2, iTimerPlayerLock)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_lockpicking")
        endif
        return
    elseif aiTimerID == iTimerPlayerHack
        Actor kPlayerHk = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerHk, LucyRef)
            StartTimer(1.2, iTimerPlayerHack)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_hacking")
        endif
        return
    elseif aiTimerID == iTimerPlayerMod
        Actor kPlayerMd = Game.GetPlayer()
        if Utility.IsInMenuMode() || IsVanillaDialogueActive(kPlayerMd, LucyRef)
            StartTimer(1.5, iTimerPlayerMod)
        else
            iHeartbeatCounter = 0
            EmitSnapshot("player_workbench_modding")
        endif
        return
    elseif aiTimerID == iTimerPlayerSneak
        Actor kPlayerSn = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerSn, LucyRef) && kPlayerSn != None && kPlayerSn.IsSneaking()
            iHeartbeatCounter = 0
            EmitSnapshot("player_sneak_start")
        endif
        return
    elseif aiTimerID == iTimerPlayerPA
        Actor kPlayerPA = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerPA, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("player_power_armor_change")
        endif
        return
    elseif aiTimerID == iTimerPlayerEncumb
        Actor kPlayerEn = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerEn, LucyRef) && kPlayerEn != None && kPlayerEn.IsOverEncumbered()
            iHeartbeatCounter = 0
            EmitSnapshot("player_overencumbered")
        endif
        return
    elseif aiTimerID == iTimerPlayerTrespass
        Actor kPlayerTr = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerTr, LucyRef) && kPlayerTr != None && kPlayerTr.IsTrespassing()
            iHeartbeatCounter = 0
            EmitSnapshot("player_trespassing")
        endif
        return
    elseif aiTimerID == iTimerPlayerRadio
        Actor kPlayerRd = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerRd, LucyRef) && Game.IsPlayerRadioOn()
            iHeartbeatCounter = 0
            EmitSnapshot("player_radio_changed")
        endif
        return
    elseif aiTimerID == iTimerLocCleared
        Actor kPlayerLC = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerLC, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("location_cleared")
        endif
        return
    elseif aiTimerID == iTimerPlayerFall
        Actor kPlayerFl = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerFl, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("player_fall_damage")
        endif
        return
    elseif aiTimerID == iTimerPlayerVert
        Actor kPlayerVt = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerVt, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("player_vertibird")
        endif
        return
    elseif aiTimerID == iTimerPlayerCripple
        Actor kPlayerCr = Game.GetPlayer()
        if !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerCr, LucyRef)
            iHeartbeatCounter = 0
            EmitSnapshot("player_crippled")
        endif
        return
    elseif aiTimerID == iTimerLocArrived
        Actor kPlayerLA = Game.GetPlayer()
        float fNowLAT = Utility.GetCurrentRealTime()
        if kPlayerLA != None && LucyRef != None && IsLucyRecruited() && !kPlayerLA.IsInCombat()
            if Utility.IsInMenuMode()
                if fLocChangeDetectedRT > 0.0 && (fNowLAT - fLocChangeDetectedRT) < 15.0
                    StartTimer(1.8, iTimerLocArrived)
                else
                    fLocChangeDetectedRT = -999.0
                    EmitSnapshot("telemetry_sync")
                endif
            elseif !IsVanillaDialogueActive(kPlayerLA, LucyRef)
                fLocChangeDetectedRT = -999.0
                fLastLocArrivedRT = fNowLAT
                iHeartbeatCounter = 0
                sLastEvSrc = "timer_loc_arrived"
                fLastEvDetectRT = fNowLAT
                EmitSnapshot("location_arrived")
            endif
        endif
        return
    elseif aiTimerID == iTimerCombatEnd
        Actor kPlayerCE = Game.GetPlayer()
        float fNowCE = Utility.GetCurrentRealTime()
        if kPlayerCE == None || LucyRef == None || kPlayerCE.IsInCombat() || LucyRef.IsInCombat() || fCombatEndPendingRT <= 0.0 || fNowCE < fCombatEndPendingRT || (fNowCE - fCombatEndPendingRT) > 15.0
            fCombatEndPendingRT = -999.0
        elseif Utility.IsInMenuMode()
            StartTimer(0.75, iTimerCombatEnd)
        elseif GetSceneBlockingReason(LucyRef, kPlayerCE) == ""
            fCombatEndPendingRT = -999.0
            fLastCombatEndRT = fNowCE
            iHeartbeatCounter = 0
            sLastEvSrc = "timer_combat_end"
            fLastEvDetectRT = fNowCE
            EmitSnapshot("combat_end")
        else
            StartTimer(0.75, iTimerCombatEnd)
        endif
        return
    elseif aiTimerID == iTimerWeatherChanged
        Actor kPlayerWC = Game.GetPlayer()
        if kPlayerWC != None && LucyRef != None && IsLucyRecruited() && !kPlayerWC.IsInCombat() && !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerWC, LucyRef)
            iHeartbeatCounter = 0
            sLastEvSrc = "timer_weather_changed"
            fLastEvDetectRT = Utility.GetCurrentRealTime()
            EmitSnapshot("weather_changed")
        endif
        return
    elseif aiTimerID == iTimerEnvShift
        Actor kPlayerES = Game.GetPlayer()
        if kPlayerES != None && LucyRef != None && IsLucyRecruited() && !kPlayerES.IsInCombat() && !Utility.IsInMenuMode() && !IsVanillaDialogueActive(kPlayerES, LucyRef)
            iHeartbeatCounter = 0
            sLastEvSrc = "timer_env_shift"
            fLastEvDetectRT = Utility.GetCurrentRealTime()
            EmitSnapshot("environment_shift")
        endif
        return
    endif

    if !bCompanionSystemV3
        ApplyEngineRuntimeINIFixes()
        Debug.OpenUserLog("LucyCompanionBridge")
        InitializeCompanionV3()
        bInitialized = true
        StartTimer(3.0, iTimerLoop)
        if !IsDedicatedVoiceDriverActive()
            StartTimer(0.15, iTimerLipSync)
        endif
        return
    elseif !bCompanionSystemV4 || !bCompanionSystemV5 || !bCompanionSystemV6
        ApplyEngineRuntimeINIFixes()
        Debug.OpenUserLog("LucyCompanionBridge")
        EnsurePlayerItems()
        bCompanionSystemV4 = true
        bCompanionSystemV5 = true
        bCompanionSystemV6 = true
        bFaceRefreshedV2 = false
        bRecruitDeclined = false
        if !IsLucyRecruited()
            bHasGreetedAtV111 = false
            MoveLucyToVault111Esplanade()
        endif
    endif

    if aiTimerID == iTimerStartup
        ApplyEngineRuntimeINIFixes()
        Debug.OpenUserLog("LucyCompanionBridge")
        Actor kPlInit = Game.GetPlayer()
        RepairFalseAutoRecruitIfNeeded(kPlInit)
        EnsurePlayerItems()
        SetupLucyActor(false)
        if kPlInit != None && LucyRef != None
            RegisterAllGameplayEvents(kPlInit, LucyRef)
        endif
        bInitialized = true
        IsDedicatedVoiceDriverActive()
        EmitSnapshot("telemetry_sync")
        StartTimer(3.0, iTimerLoop)
        if kPlInit != None && LucyRef != None && IsLucyRecruited() && IsCompanionInSpeechRange(LucyRef, kPlInit, 2200.0) && !IsDedicatedVoiceDriverActive()
            StartTimer(0.15, iTimerLipSync)
        endif
    elseif aiTimerID == iTimerLoop
        Actor kPlayer = Game.GetPlayer()
        float fNextLoopInterval = 3.0
        if kPlayer != None && LucyRef != None
            RepairFalseAutoRecruitIfNeeded(kPlayer)
            if iSensorEventsVersion < 200
                RegisterAllGameplayEvents(kPlayer, LucyRef)
            endif
            RegisterForRadiationDamageEvent(kPlayer)
            if !IsLucyRecruited()
                if LucyRef.IsDisabled()
                    LucyRef.Enable(false)
                endif
                LucyRef.SetAlpha(1.0, false)
                if Vault111ExitMarkerRef != None && (LucyRef.GetWorldSpace() != Vault111ExitMarkerRef.GetWorldSpace() || LucyRef.GetDistance(Vault111ExitMarkerRef) > 850.0)
                    MoveLucyToVault111Esplanade()
                endif
                if !bFaceRefreshedV2 && LucyRef.Is3DLoaded()
                    bFaceRefreshedV2 = true
                    ApplyLucyCompanionKeywords()
                    LucyRef.EvaluatePackage()
                endif
                bool bOffElevator = true
                if Vault111ExitMarkerRef != None && kPlayer.GetWorldSpace() == Vault111ExitMarkerRef.GetWorldSpace() && kPlayer.GetDistance(Vault111ExitMarkerRef) <= 175.0
                    bOffElevator = false
                endif
                if !bHasGreetedAtV111 && bOffElevator && LucyRef.GetParentCell() == kPlayer.GetParentCell() && kPlayer.GetDistance(LucyRef) < 800.0
                    bHasGreetedAtV111 = true
                    Debug.Notification("[Lucy MacLean (Vault 33) waves at you — Walk up and press E to talk to her]")
                    EmitSnapshot("v111_greeting")
                endif
                StartTimer(3.0, iTimerLoop)
                return
            endif

            SetupLucyActor(false)
            CheckTrackedStatsForAffinity()

            int iTelLoc = 0
            Location kTelLoc = kPlayer.GetCurrentLocation()
            bool bCurCleared = false
            if kTelLoc != None
                iTelLoc = kTelLoc.GetFormID()
                bCurCleared = kTelLoc.IsCleared()
            endif
            int iTelCell = 0
            bool bCurInterior = bCachedInterior
            Cell kTelCell = kPlayer.GetParentCell()
            if kTelCell != None
                iTelCell = kTelCell.GetFormID()
                bCurInterior = kTelCell.IsInterior()
            endif
            bool bMenuLoop = Utility.IsInMenuMode()
            bool bNeedMenuExitSync = false
            if bMenuLoop
                bWasInMenu = true
            elseif bWasInMenu
                bWasInMenu = false
                bNeedMenuExitSync = true
            endif
            float fNowTel = Utility.GetCurrentRealTime()
            bool bPlayerCombatFast = kPlayer.IsInCombat()
            if bNeedMenuExitSync || iTelLoc != iLastTelemetryLocFID || iTelCell != iLastTelemetryCellFID || !bHasCachedWorldMeta || (!bPlayerCombatFast && (fLastTelemetrySyncRT <= 0.0 || fNowTel < fLastTelemetrySyncRT || (fNowTel - fLastTelemetrySyncRT) >= 24.0))
                EmitSnapshot("telemetry_sync")
            endif

            bool bVanillaBusy = IsVanillaDialogueActive(kPlayer, LucyRef)
            string sSceneReason = GetSceneBlockingReason(LucyRef, kPlayer)
            bool bSceneBusy = (sSceneReason != "")
            bLastVanillaBusy = bVanillaBusy
            bCachedLucyActive = true

            bool bIntTransition = false
            if iLastArrivedCellFID == 0 && iTelCell != 0
                iLastArrivedCellFID = iTelCell
                bLastArrivedInterior = bCurInterior
            elseif iTelCell != 0 && iTelCell != iLastArrivedCellFID
                if bCurInterior != bLastArrivedInterior
                    bIntTransition = true
                endif
                iLastArrivedCellFID = iTelCell
                bLastArrivedInterior = bCurInterior
            endif

            if (iTelLoc != 0 && iTelLoc != iLastLocFID) || bIntTransition
                int iPrevKnownLoc = iLastLocFID
                if iTelLoc != 0
                    iLastLocFID = iTelLoc
                endif
                bWasLocCleared = bCurCleared
                float fNowLA = Utility.GetCurrentRealTime()
                if (iPrevKnownLoc != 0 || bIntTransition) && !kPlayer.IsInCombat() && (fNowLA < fLastLocArrivedRT || (fNowLA - fLastLocArrivedRT) >= 22.0)
                    fLocChangeDetectedRT = fNowLA
                    StartTimer(2.0, iTimerLocArrived)
                endif
            elseif iTelLoc != 0 && bCurCleared && !bWasLocCleared
                bWasLocCleared = true
                float fNowLC = Utility.GetCurrentRealTime()
                if !bVanillaBusy && (fNowLC < fLastLocClearedRT || (fNowLC - fLastLocClearedRT) >= 25.0)
                    fLastLocClearedRT = fNowLC
                    StartTimer(1.5, iTimerLocCleared)
                endif
            endif

            int iModsNow = GetTotalCraftedCount()
            if iLastModsCrafted >= 0 && iModsNow > iLastModsCrafted && !Utility.IsInMenuMode()
                iLastModsCrafted = iModsNow
                iSitModsBaseline = iModsNow
                float fNowMd = Utility.GetCurrentRealTime()
                if fNowMd < fLastPlayerModRT || (fNowMd - fLastPlayerModRT) >= 15.0
                    fLastPlayerModRT = fNowMd
                    StartTimer(1.0, iTimerPlayerMod)
                endif
            elseif iLastModsCrafted < 0
                iLastModsCrafted = iModsNow
            endif

            ; Power Armor, Overencumbered, Trespassing, Radio senses out of combat
            if !bPlayerCombatFast && !LucyRef.IsInCombat()
                bool bCurPA = kPlayer.IsInPowerArmor()
                if bCurPA != bWasInPowerArmor
                    bWasInPowerArmor = bCurPA
                    float fNowPA = Utility.GetCurrentRealTime()
                    if !bVanillaBusy && (fNowPA < fLastPlayerPART || (fNowPA - fLastPlayerPART) >= 18.0)
                        fLastPlayerPART = fNowPA
                        StartTimer(1.4, iTimerPlayerPA)
                    endif
                endif

                bool bCurEnc = kPlayer.IsOverEncumbered()
                if bCurEnc && !bWasOverEncumbered
                    bWasOverEncumbered = true
                    float fNowEn = Utility.GetCurrentRealTime()
                    if !bVanillaBusy && (fNowEn < fLastPlayerEncumbRT || (fNowEn - fLastPlayerEncumbRT) >= 40.0)
                        fLastPlayerEncumbRT = fNowEn
                        StartTimer(1.5, iTimerPlayerEncumb)
                    endif
                elseif !bCurEnc
                    bWasOverEncumbered = false
                endif

                bool bCurTresp = kPlayer.IsTrespassing()
                if bCurTresp && !bWasTrespassing
                    bWasTrespassing = true
                    float fNowTr = Utility.GetCurrentRealTime()
                    if !bVanillaBusy && (fNowTr < fLastPlayerTrespassRT || (fNowTr - fLastPlayerTrespassRT) >= 40.0)
                        fLastPlayerTrespassRT = fNowTr
                        StartTimer(1.5, iTimerPlayerTrespass)
                    endif
                elseif !bCurTresp
                    bWasTrespassing = false
                endif

                bool bCurRadio = Game.IsPlayerRadioOn()
                int iCurFreq = 0
                if bCurRadio
                    iCurFreq = (Game.GetPlayerRadioFrequency() * 10.0) as int
                endif
                if bCurRadio && (!bWasRadioOn || (iCurFreq != iLastRadioFreq && iCurFreq > 0))
                    bWasRadioOn = true
                    iLastRadioFreq = iCurFreq
                    float fNowRad = Utility.GetCurrentRealTime()
                    if !bVanillaBusy && (fNowRad < fLastPlayerRadioRT || (fNowRad - fLastPlayerRadioRT) >= 30.0)
                        fLastPlayerRadioRT = fNowRad
                        StartTimer(2.0, iTimerPlayerRadio)
                    endif
                elseif !bCurRadio
                    bWasRadioOn = false
                endif

                if !Utility.IsInMenuMode() && bHasCachedWorldMeta
                    if !bCurInterior
                        Weather kCurW = Weather.GetCurrentWeather()
                        int iWFID = 0
                        int iWCls = 0
                        if kCurW != None
                            iWFID = kCurW.GetFormID()
                            iWCls = kCurW.GetClassification()
                        endif
                        if iLastSeenWthrClass < 0
                            iLastSeenWthrClass = iWCls
                            iLastSeenWthrFID = iWFID
                        elseif iWCls != iLastSeenWthrClass || (iWFID != iLastSeenWthrFID && (iWCls >= 1 || iLastSeenWthrClass >= 1))
                            iLastSeenWthrClass = iWCls
                            iLastSeenWthrFID = iWFID
                            float fNowW = Utility.GetCurrentRealTime()
                            if !bVanillaBusy && (fLastWeatherEvtRT <= 0.0 || fNowW < fLastWeatherEvtRT || (fNowW - fLastWeatherEvtRT) >= 40.0)
                                fLastWeatherEvtRT = fNowW
                                StartTimer(1.5, iTimerWeatherChanged)
                            endif
                        else
                            iLastSeenWthrFID = iWFID
                        endif
                    endif

                    float fGTNow = Utility.GetCurrentGameTime()
                    int iHrNow = ((fGTNow - (fGTNow as int)) * 24.0) as int
                    int iPeriod = 0
                    if iHrNow >= 5 && iHrNow < 8
                        iPeriod = 1
                    elseif iHrNow >= 8 && iHrNow < 17
                        iPeriod = 2
                    elseif iHrNow >= 17 && iHrNow < 21
                        iPeriod = 3
                    endif
                    if iLastTimePeriod < 0
                        iLastTimePeriod = iPeriod
                    elseif iPeriod != iLastTimePeriod
                        iLastTimePeriod = iPeriod
                        float fNowES = Utility.GetCurrentRealTime()
                        if !bVanillaBusy && (fLastEnvShiftRT <= 0.0 || fNowES < fLastEnvShiftRT || (fNowES - fLastEnvShiftRT) >= 40.0)
                            fLastEnvShiftRT = fNowES
                            sEnvShiftKind = "time_of_day"
                            StartTimer(1.5, iTimerEnvShift)
                        endif
                    endif

                    int iCurLight = kPlayer.GetLightLevel() as int
                    if iCurLight < 28 && !bWasDarkPlace
                        bWasDarkPlace = true
                        float fNowDL = Utility.GetCurrentRealTime()
                        if !bVanillaBusy && (fLastEnvShiftRT <= 0.0 || fNowDL < fLastEnvShiftRT || (fNowDL - fLastEnvShiftRT) >= 40.0)
                            fLastEnvShiftRT = fNowDL
                            sEnvShiftKind = "darkness"
                            StartTimer(1.5, iTimerEnvShift)
                        endif
                    elseif iCurLight >= 42 && bWasDarkPlace
                        bWasDarkPlace = false
                    endif
                endif
            endif

            float fNowGT = Utility.GetCurrentGameTime()
            if fLastGameTime > 0.0
                float fHoursPassed = (fNowGT - fLastGameTime) * 24.0
                float fNowWT = Utility.GetCurrentRealTime()
                if fHoursPassed >= 1.15 && iTelLoc == iPrevTickLoc && (fNowWT < fLastPlayerSleepRT || (fNowWT - fLastPlayerSleepRT) > 12.0)
                    if fNowWT < fLastPlayerWaitRT || (fNowWT - fLastPlayerWaitRT) >= 20.0
                        fLastPlayerWaitRT = fNowWT
                        iLastSleepWaitHours = (fHoursPassed + 0.5) as int
                        if !bVanillaBusy
                            EmitSnapshot("player_wait")
                        endif
                    endif
                endif
            endif
            fLastGameTime = fNowGT
            iPrevTickLoc = iTelLoc

            Weapon kCurLWeap = LucyRef.GetEquippedWeapon()
            if kCurLWeap != None
                int iCurLWFID = kCurLWeap.GetFormID()
                if iLastLucyWeapFID != 0 && iCurLWFID != iLastLucyWeapFID
                    iLastLucyWeapFID = iCurLWFID
                    iLastGivenItemFID = iCurLWFID
                    sLastGivenItemKind = "weapon"
                    StartTimer(1.0, iTimerItemGiven)
                else
                    iLastLucyWeapFID = iCurLWFID
                endif
            endif

            int iCurRads = GetPlayerRads(kPlayer)
            if (iCurRads - iLastPlayerRads) >= 12
                float fNowRd = Utility.GetCurrentRealTime()
                if fNowRd < fLastPlayerRadsRT || (fNowRd - fLastPlayerRadsRT) >= 22.0
                    fLastPlayerRadsRT = fNowRd
                    StartTimer(1.2, iTimerPlayerRads)
                endif
            endif
            iLastPlayerRads = iCurRads

            int iCurPHP = (kPlayer.GetValuePercentage(Game.GetHealthAV()) * 100.0) as int
            if iCurPHP < 48 && (iLastPlayerHP - iCurPHP) >= 18 && !bVanillaBusy
                float fNowPH = Utility.GetCurrentRealTime()
                if fNowPH < fLastPlayerHurtRT || (fNowPH - fLastPlayerHurtRT) >= 22.0
                    fLastPlayerHurtRT = fNowPH
                    EmitSnapshot("player_hurt")
                endif
            endif
            iLastPlayerHP = iCurPHP

            bool bNowCombat = kPlayer.IsInCombat() || LucyRef.IsInCombat() || LucyRef.GetCombatState() != 0
            bool bNowBleed = LucyRef.IsBleedingOut()
            float fNow = Utility.GetCurrentRealTime()
            if bNowCombat
                fLastCombatActivityRT = fNow
                fNextLoopInterval = 1.0
            endif

            if iLastTotalKills < 0
                iLastTotalKills = GetTotalKillsCount()
            endif
            int iCurTotalKills = GetTotalKillsCount()
            bool bEnemyKilled = false
            bool bPlayerKillStatInc = (iCurTotalKills > iLastTotalKills)
            if bPlayerKillStatInc
                iLastTotalKills = iCurTotalKills
                bEnemyKilled = true
            endif
            Actor kDeadVictim = None
            if kTrackedEnemy1 != None && kTrackedEnemy1.IsDead()
                kDeadVictim = kTrackedEnemy1
                kTrackedEnemy1 = None
                bEnemyKilled = true
            endif
            if kTrackedEnemy2 != None && kTrackedEnemy2.IsDead()
                if kDeadVictim == None
                    kDeadVictim = kTrackedEnemy2
                endif
                kTrackedEnemy2 = None
                bEnemyKilled = true
            endif
            if kDeadVictim != None
                kLastKilledEnemy = kDeadVictim
                ActorBase kDVB = kDeadVictim.GetActorBase()
                if kDVB != None
                    iLastKilledEnemyFID = kDVB.GetFormID()
                endif
                Race kDVR = kDeadVictim.GetRace()
                if kDVR != None
                    iLastKilledEnemyRaceFID = kDVR.GetFormID()
                endif
                sLastKilledEnemyFaction = DetectActorFactionTag(kDeadVictim)
                bLastKilledEnemyPA = kDeadVictim.IsInPowerArmor()
                Weapon kDVW = kDeadVictim.GetEquippedWeapon()
                if kDVW != None
                    iLastKilledEnemyWeapFID = kDVW.GetFormID()
                else
                    iLastKilledEnemyWeapFID = 0
                endif
                Actor kEngKiller = kDeadVictim.GetKiller()
                if kEngKiller == kPlayer || bPlayerKillStatInc
                    sLastKillerRole = "player"
                    iLastKillerFID = 20
                elseif kEngKiller == LucyRef
                    sLastKillerRole = "lucy"
                    iLastKillerFID = 0x00000820
                elseif kEngKiller != None && kEngKiller != kPlayer && kEngKiller != LucyRef
                    bEnemyKilled = false
                else
                    sLastKillerRole = "lucy"
                    iLastKillerFID = 0x00000820
                endif
            elseif bPlayerKillStatInc
                sLastKillerRole = "player"
                iLastKillerFID = 20
            endif

            Actor kCurT1 = kPlayer.GetCombatTarget()
            if kCurT1 != None && !kCurT1.IsDead()
                kTrackedEnemy1 = kCurT1
            endif
            Actor kCurT2 = LucyRef.GetCombatTarget()
            if kCurT2 != None && !kCurT2.IsDead()
                kTrackedEnemy2 = kCurT2
            endif

            if bNowCombat
                ClearCompanionLookAtIfActive(LucyRef)
            elseif !LucyRef.IsTalking()
                if fLastLipEndRT <= 0.0 || fNow < fLastLipEndRT || (fNow - fLastLipEndRT) >= 1.5
                    RestoreLucyMovementRestraint(LucyRef)
                endif
            endif

            if IsCompanionInSpeechRange(LucyRef, kPlayer, 2200.0) && !IsDedicatedVoiceDriverActive()
                if fLastLipPollRT <= 0.0 || fNow < fLastLipPollRT || (fNow - fLastLipPollRT) > 2.0
                    StartTimer(0.12, iTimerLipSync)
                endif
            endif

            bool bFiredCombatBark = false
            if bEnemyKilled && !bNowBleed
                if bSceneBusy
                    EmitDiag("combat_kill", "loop_kill", "skipped", "scene:" + sSceneReason, 0.0, LucyRef.IsTalking(), bNowCombat)
                elseif fLastKillBarkRT > 0.0 && fNow >= fLastKillBarkRT && (fNow - fLastKillBarkRT) < 3.5
                    EmitDiag("combat_kill", "loop_kill", "skipped", "cooldown_3.5s", fNow - fLastKillBarkRT, LucyRef.IsTalking(), bNowCombat)
                elseif fLastCombatStartRT > 0.0 && fNow >= fLastCombatStartRT && (fNow - fLastCombatStartRT) < 1.5
                    EmitDiag("combat_kill", "loop_kill", "skipped", "post_combat_start_1.5s", fNow - fLastCombatStartRT, LucyRef.IsTalking(), bNowCombat)
                else
                    fLastKillBarkRT = fNow
                    fLastCombatTauntRT = fNow
                    bFiredCombatBark = true
                    if kDeadVictim != None
                        sLastEvSrc = "loop_kill_tracked"
                    else
                        sLastEvSrc = "loop_kill_stat"
                    endif
                    fLastEvDetectRT = fNow
                    EmitSnapshot("combat_kill")
                endif
            endif

            if bNowCombat && !bWasInCombat
                bWasInCombat = true
                fCombatEndPendingRT = -999.0
                CancelTimer(iTimerCombatEnd)
                iHeartbeatCounter = 0
                if bSceneBusy
                    EmitDiag("combat_start", "loop_combat_start", "skipped", "scene:" + sSceneReason, 0.0, LucyRef.IsTalking(), bNowCombat)
                elseif bFiredCombatBark
                    EmitDiag("combat_start", "loop_combat_start", "skipped", "paired_with_kill", 0.0, LucyRef.IsTalking(), bNowCombat)
                elseif fLastCombatStartRT > 0.0 && fNow >= fLastCombatStartRT && (fNow - fLastCombatStartRT) < 14.0
                    EmitDiag("combat_start", "loop_combat_start", "skipped", "cooldown_14s", fNow - fLastCombatStartRT, LucyRef.IsTalking(), bNowCombat)
                else
                    fLastCombatStartRT = fNow
                    fLastCombatTauntRT = fNow
                    sLastEvSrc = "loop_combat_start"
                    fLastEvDetectRT = fNow
                    EmitSnapshot("combat_start")
                endif
            elseif !bNowCombat && bWasInCombat
                bWasInCombat = false
                fLastCombatActivityRT = fNow
                iHeartbeatCounter = 0
                kTrackedEnemy1 = None
                kTrackedEnemy2 = None
                if bSceneBusy
                    EmitDiag("combat_end", "loop_combat_end", "skipped", "scene:" + sSceneReason, 0.0, LucyRef.IsTalking(), bNowCombat)
                    EmitSnapshot("telemetry_sync")
                elseif bFiredCombatBark
                    EmitDiag("combat_end", "loop_combat_end", "skipped", "paired_with_kill", 0.0, LucyRef.IsTalking(), bNowCombat)
                    EmitSnapshot("telemetry_sync")
                elseif fLastKillBarkRT > 0.0 && fNow >= fLastKillBarkRT && (fNow - fLastKillBarkRT) < 3.0
                    EmitDiag("combat_end", "loop_combat_end", "skipped", "post_kill_3s", fNow - fLastKillBarkRT, LucyRef.IsTalking(), bNowCombat)
                    EmitSnapshot("telemetry_sync")
                elseif fLastCombatEndRT > 0.0 && fNow >= fLastCombatEndRT && (fNow - fLastCombatEndRT) < 12.0
                    EmitDiag("combat_end", "loop_combat_end", "skipped", "cooldown_12s", fNow - fLastCombatEndRT, LucyRef.IsTalking(), bNowCombat)
                    EmitSnapshot("telemetry_sync")
                elseif Utility.IsInMenuMode()
                    fCombatEndPendingRT = fNow
                    StartTimer(0.75, iTimerCombatEnd)
                    EmitSnapshot("telemetry_sync")
                else
                    fLastCombatEndRT = fNow
                    sLastEvSrc = "loop_combat_end"
                    fLastEvDetectRT = fNow
                    EmitSnapshot("combat_end")
                endif
            elseif bNowBleed && !bWasBleedingOut
                NotifyLucyEnteredBleedout()
            elseif !bNowBleed && bWasBleedingOut
                bWasBleedingOut = false
                iHeartbeatCounter = 0
                if !bVanillaBusy
                    EmitSnapshot("companion_recovered")
                endif
            elseif bNowCombat && bWasInCombat && !bNowBleed && !Utility.IsInMenuMode()
                if bSceneBusy
                    EmitDiag("combat_taunt", "loop_combat_taunt", "skipped", "scene:" + sSceneReason, 0.0, LucyRef.IsTalking(), bNowCombat)
                elseif bFiredCombatBark
                    EmitDiag("combat_taunt", "loop_combat_taunt", "skipped", "paired_with_kill", 0.0, LucyRef.IsTalking(), bNowCombat)
                elseif fLastCombatTauntRT > 0.0 && fNow >= fLastCombatTauntRT && (fNow - fLastCombatTauntRT) < 6.0
                    EmitDiag("combat_taunt", "loop_combat_taunt", "skipped", "cooldown_6s", fNow - fLastCombatTauntRT, LucyRef.IsTalking(), bNowCombat)
                elseif fLastCombatStartRT > 0.0 && fNow >= fLastCombatStartRT && (fNow - fLastCombatStartRT) < 3.5
                    EmitDiag("combat_taunt", "loop_combat_taunt", "skipped", "post_combat_start_3.5s", fNow - fLastCombatStartRT, LucyRef.IsTalking(), bNowCombat)
                elseif fLastKillBarkRT > 0.0 && fNow >= fLastKillBarkRT && (fNow - fLastKillBarkRT) < 3.5
                    EmitDiag("combat_taunt", "loop_combat_taunt", "skipped", "post_kill_3.5s", fNow - fLastKillBarkRT, LucyRef.IsTalking(), bNowCombat)
                else
                    fLastCombatTauntRT = fNow
                    sLastEvSrc = "loop_combat_taunt"
                    fLastEvDetectRT = fNow
                    EmitSnapshot("combat_taunt")
                endif
            elseif !bNowCombat && !bNowBleed && !Utility.IsInMenuMode()
                iHeartbeatCounter += 1
                if iHeartbeatCounter >= 6
                    if bVanillaBusy
                        iHeartbeatCounter = 5
                    else
                        iHeartbeatCounter = 0
                        EmitSnapshot("heartbeat")
                    endif
                endif
            endif
        endif
        StartTimer(fNextLoopInterval, iTimerLoop)
    endif
EndEvent

Function TriggerSnapshot(string asEventName)
    Debug.OpenUserLog("LucyCompanionBridge")
    iHeartbeatCounter = 0
    EmitSnapshot(asEventName)
EndFunction

Function CommandOpenInGameChat()
    ApplyEngineRuntimeINIFixes()
    Debug.Notification("[Pip-Boy Comms HUD opened on screen — Type to Lucy and press ENTER]")
    TriggerSnapshot("open_chat")
EndFunction

Function CommandAskWhatDoYouThink()
    if !IsLucyRecruited()
        Debug.Notification("[Lucy MacLean is waiting at the Vault 111 exterior overlook to be recruited]")
        return
    endif
    Debug.Notification("[Asking Lucy MacLean...]")
    TriggerSnapshot("what_do_you_think")
EndFunction

Function CommandSetWaitHere(bool abFromChat)
    if !IsLucyRecruited()
        if !abFromChat
            Debug.Notification("[Recruit Lucy MacLean at the Vault 111 overlook first]")
        endif
        return
    endif
    bool bAlreadyWaitingHere = GlobWaitMode != None && GlobWaitMode.GetValue() >= 0.5 && GlobWaitMode.GetValue() < 1.5
    if GlobWaitMode != None
        GlobWaitMode.SetValue(1.0)
    endif
    if LucyRef != None
        if !LucyRef.IsInCombat()
            LucyRef.SetRestrained(true)
        endif
        LucyRef.EvaluatePackage()
    endif
    if abFromChat && bAlreadyWaitingHere
        return
    endif
    Debug.Notification("[Lucy MacLean: Waiting right here]")
    if !abFromChat
        TriggerSnapshot("wait_here")
    endif
EndFunction

Function CommandSetFollowMe(bool abFromChat)
    if !IsLucyRecruited()
        if !abFromChat
            Debug.Notification("[Recruit Lucy MacLean at the Vault 111 overlook first]")
        endif
        return
    endif
    bool bAlreadyFollowing = GlobWaitMode != None && GlobWaitMode.GetValue() < 0.5
    if GlobWaitMode != None
        GlobWaitMode.SetValue(0.0)
    endif
    if LucyRef != None
        LucyRef.SetRestrained(false)
        LucyRef.EvaluatePackage()
    endif
    SetupLucyActor(false)
    if abFromChat && bAlreadyFollowing
        return
    endif
    Debug.Notification("[Lucy MacLean: Following you — Let's get to it!]")
    if !abFromChat
        TriggerSnapshot("follow_me")
    endif
EndFunction

Function CommandSendToSanctuary(bool abFromChat)
    if !IsLucyRecruited()
        if !abFromChat
            Debug.Notification("[Recruit Lucy MacLean at the Vault 111 overlook first]")
        endif
        return
    endif
    bool bAlreadySanc = GlobWaitMode != None && GlobWaitMode.GetValue() >= 1.5
    if GlobWaitMode != None
        GlobWaitMode.SetValue(2.0)
    endif
    if LucyRef != None
        LucyRef.SetRestrained(false)
        ObjectReference kSancMarker = Game.GetFormFromFile(0x0001CA7E, "Fallout4.esm") as ObjectReference
        Actor kPlayer = Game.GetPlayer()
        if kSancMarker != None && kPlayer != None && kPlayer.GetDistance(kSancMarker) < 3500.0
            LucyRef.MoveTo(kSancMarker, 80.0, 80.0, 0.0, false)
            if LucyRef.Is3DLoaded()
                LucyRef.MoveToNearestNavmeshLocation()
            endif
        endif
        LucyRef.EvaluatePackage()
    endif
    if abFromChat && bAlreadySanc
        return
    endif
    Debug.Notification("[Lucy MacLean: Heading to Sanctuary Hills to wait for you]")
    if !abFromChat
        TriggerSnapshot("wait_here")
    endif
EndFunction

Function CommandToggleFollowWait()
    if !IsLucyRecruited()
        Debug.Notification("[Recruit Lucy MacLean at the Vault 111 overlook first]")
        return
    endif
    if GlobWaitMode == None
        return
    endif
    if GlobWaitMode.GetValue() < 0.5
        CommandSetWaitHere(false)
    else
        CommandSetFollowMe(false)
    endif
EndFunction

Function CommandTellLoreStory()
    if !IsLucyRecruited()
        Debug.Notification("[Lucy MacLean is waiting at the Vault 111 exterior overlook]")
        return
    endif
    Debug.Notification("[Lucy MacLean: Vault 33 & Wasteland Chat...]")
    TriggerSnapshot("campfire")
EndFunction

Function CommandSummonLucy()
    if !IsLucyRecruited()
        Actor kPlayer = Game.GetPlayer()
        if kPlayer != None && LucyRef != None
            if LucyRef.IsDisabled()
                LucyRef.Enable(false)
            endif
            LucyRef.SetAlpha(1.0, false)
            float fAng = kPlayer.GetAngleZ()
            LucyRef.MoveTo(kPlayer, 150.0 * Math.Sin(fAng), 150.0 * Math.Cos(fAng), 0.0, false)
            LucyRef.MoveToNearestNavmeshLocation()
            OnLucyActivated()
        endif
        return
    endif
    if GlobWaitMode != None
        GlobWaitMode.SetValue(0.0)
    endif
    if LucyRef != None
        LucyRef.ResetHealthAndLimbs()
    endif
    bFaceRefreshedV2 = false
    SetupLucyActor(true)
    Debug.Notification("[Lucy MacLean moved to your position — Let's get to it!]")
    TriggerSnapshot("follow_me")
EndFunction

string Function BoolToJson(bool abVal)
    if abVal
        return "true"
    endif
    return "false"
EndFunction

Function ProbeEnemyFactions()
    if bEnemyFactionsProbed
        return
    endif
    bEnemyFactionsProbed = true
    kFacForged = Game.GetFormFromFile(0x0013101D, "Fallout4.esm") as Faction
    kFacRaider = Game.GetFormFromFile(0x0001CBED, "Fallout4.esm") as Faction
    kFacGunner = Game.GetFormFromFile(0x00058303, "Fallout4.esm") as Faction
    kFacTriggerman = Game.GetFormFromFile(0x00083AD0, "Fallout4.esm") as Faction
    kFacCoA = Game.GetFormFromFile(0x0002FB84, "Fallout4.esm") as Faction
    kFacBoS = Game.GetFormFromFile(0x0005DE41, "Fallout4.esm") as Faction
    kFacSynth = Game.GetFormFromFile(0x00083B31, "Fallout4.esm") as Faction
    kFacInstitute = Game.GetFormFromFile(0x0005E558, "Fallout4.esm") as Faction
    kFacRailroad = Game.GetFormFromFile(0x000994F6, "Fallout4.esm") as Faction
    kFacMinutemen = Game.GetFormFromFile(0x00068043, "Fallout4.esm") as Faction
    kFacScavenger = Game.GetFormFromFile(0x000342D0, "Fallout4.esm") as Faction
    kFacScavenger2 = Game.GetFormFromFile(0x000392FA, "Fallout4.esm") as Faction
    kFacSuperMutant = Game.GetFormFromFile(0x00058305, "Fallout4.esm") as Faction
    kFacFeralGhoul = Game.GetFormFromFile(0x00077C6C, "Fallout4.esm") as Faction
EndFunction

string Function DetectActorFactionTag(Actor akAct)
    if akAct == None
        return ""
    endif
    ProbeEnemyFactions()
    if kFacForged != None && akAct.IsInFaction(kFacForged)
        return "forged"
    elseif kFacRaider != None && akAct.IsInFaction(kFacRaider)
        return "raider"
    elseif kFacGunner != None && akAct.IsInFaction(kFacGunner)
        return "gunner"
    elseif kFacTriggerman != None && akAct.IsInFaction(kFacTriggerman)
        return "triggerman"
    elseif kFacCoA != None && akAct.IsInFaction(kFacCoA)
        return "coa"
    elseif kFacBoS != None && akAct.IsInFaction(kFacBoS)
        return "bos"
    elseif kFacSynth != None && akAct.IsInFaction(kFacSynth)
        return "synth"
    elseif kFacInstitute != None && akAct.IsInFaction(kFacInstitute)
        return "institute"
    elseif kFacRailroad != None && akAct.IsInFaction(kFacRailroad)
        return "railroad"
    elseif kFacMinutemen != None && akAct.IsInFaction(kFacMinutemen)
        return "minutemen"
    elseif (kFacScavenger != None && akAct.IsInFaction(kFacScavenger)) || (kFacScavenger2 != None && akAct.IsInFaction(kFacScavenger2))
        return "scavenger"
    elseif kFacSuperMutant != None && akAct.IsInFaction(kFacSuperMutant)
        return "super_mutant"
    elseif kFacFeralGhoul != None && akAct.IsInFaction(kFacFeralGhoul)
        return "feral_ghoul"
    endif
    return ""
EndFunction

string Function BuildActorJson(Actor akPlayer, Actor akOther)
    if akOther == None || akOther == akPlayer || akOther == LucyRef
        return ""
    endif
    int iBaseFID = 0
    ActorBase kBase = akOther.GetActorBase()
    if kBase != None
        iBaseFID = kBase.GetFormID()
    endif
    int iRaceFID = 0
    Race kRace = akOther.GetRace()
    if kRace != None
        iRaceFID = kRace.GetFormID()
    endif
    int iDistM = (akPlayer.GetDistance(akOther) * 0.01428) as int
    bool bDead = akOther.IsDead()
    bool bCombat = akOther.IsInCombat()
    bool bHostile = akOther.IsHostileToActor(akPlayer)
    bool bTeammate = akOther.IsPlayerTeammate()
    string sFac = DetectActorFactionTag(akOther)
    bool bOtherPA = akOther.IsInPowerArmor()
    int iOtherWeapFID = 0
    Weapon kOW = akOther.GetEquippedWeapon()
    if kOW != None
        iOtherWeapFID = kOW.GetFormID()
    endif

    return "{\"base_fid\":" + iBaseFID + ",\"race_fid\":" + iRaceFID + ",\"faction\":\"" + sFac + "\",\"power_armor\":" + BoolToJson(bOtherPA) + ",\"weap_fid\":" + iOtherWeapFID + ",\"dist_m\":" + iDistM + ",\"dead\":" + BoolToJson(bDead) + ",\"in_combat\":" + BoolToJson(bCombat) + ",\"hostile\":" + BoolToJson(bHostile) + ",\"teammate\":" + BoolToJson(bTeammate) + "}"
EndFunction

int Function GetBarkSoundFormID(string asEventName)
    if asEventName == "v111_greeting"
        return 0x000890
    elseif asEventName == "recruited"
        return 0x000891
    elseif asEventName == "recruit_declined"
        return 0x000892
    elseif asEventName == "dismissed"
        return 0x000893
    elseif asEventName == "follow_me"
        return 0x000894
    elseif asEventName == "wait_here"
        return 0x000895
    elseif asEventName == "combat_start"
        return 0x000896
    elseif asEventName == "combat_end"
        return 0x000897
    elseif asEventName == "companion_hurt"
        return 0x000898
    elseif asEventName == "companion_recovered"
        return 0x000899
    elseif asEventName == "affinity_like"
        return 0x00089A
    elseif asEventName == "affinity_love"
        return 0x00089B
    elseif asEventName == "affinity_dislike"
        return 0x00089C
    elseif asEventName == "affinity_hate"
        return 0x00089D
    elseif asEventName == "affinity_max_perk"
        return 0x00089E
    elseif asEventName == "story_intro"
        return 0x00089F
    endif
    return 0
EndFunction

bool Function PlayInGameBark(string asEventName)
    return false
EndFunction

bool Function IsFastReactiveEvent(string asEventName)
    if asEventName == "combat_kill" || asEventName == "player_pickup" || asEventName == "combat_start" || asEventName == "combat_taunt" || asEventName == "combat_end"
        return true
    endif
    if asEventName == "companion_item_given" || asEventName == "player_gear_changed" || asEventName == "player_drop_item" || asEventName == "companion_hurt" || asEventName == "companion_recovered" || asEventName == "player_hurt" || asEventName == "player_fall_damage" || asEventName == "player_crippled"
        return true
    endif
    return false
EndFunction

Function EmitSnapshot(string asEventName)
    bool bVoicedInGame = PlayInGameBark(asEventName)
    Actor kPlayer = Game.GetPlayer()
    if kPlayer == None
        return
    endif

    float fFastChkRT = Utility.GetCurrentRealTime()
    if asEventName == "telemetry_sync" && fLastEvDetectRT <= 0.0
        fLastEvDetectRT = fFastChkRT
    endif
    bool bPlayerCombatFast = kPlayer.IsInCombat()
    bool bLucyCombatFast = (LucyRef != None && LucyRef.IsInCombat())
    bool bInCombatFast = bPlayerCombatFast || bLucyCombatFast || (fLastKillBarkRT > 0.0 && fFastChkRT >= fLastKillBarkRT && (fFastChkRT - fLastKillBarkRT) < 10.0)
    bool bFastSnap = bHasCachedWorldMeta && (IsFastReactiveEvent(asEventName) || (asEventName == "telemetry_sync" && bInCombatFast))

    string sGameHour = sCachedGameHour
    if !bFastSnap
        float fGameTime = Utility.GetCurrentGameTime()
        int iDays = fGameTime as int
        float fHoursTotal = (fGameTime - iDays) * 24.0
        int iHour = fHoursTotal as int
        int iMin = ((fHoursTotal - iHour) * 60.0) as int
        string sHour = "" + iHour
        if iHour < 10
            sHour = "0" + iHour
        endif
        string sMin = "" + iMin
        if iMin < 10
            sMin = "0" + iMin
        endif
        sGameHour = sHour + ":" + sMin
        sCachedGameHour = sGameHour
        iCachedDaysPassed = iDays
    endif

    int iLocFID = iLastTelemetryLocFID
    bool bLocCleared = bWasLocCleared
    int iCellFID = iLastTelemetryCellFID
    bool bInterior = bCachedInterior
    int iWSFID = iCachedWSFID
    if !bFastSnap || asEventName == "telemetry_sync" || (iLastTelemetryLocFID <= 0 && iLastTelemetryCellFID <= 0)
        iLocFID = 0
        Location kLoc = kPlayer.GetCurrentLocation()
        if kLoc != None
            iLocFID = kLoc.GetFormID()
            if !bFastSnap
                bLocCleared = kLoc.IsCleared()
            endif
        endif
        iCellFID = 0
        bInterior = false
        Cell kCell = kPlayer.GetParentCell()
        if kCell != None
            iCellFID = kCell.GetFormID()
            bInterior = kCell.IsInterior()
        endif
        iWSFID = 0
        WorldSpace kWS = kPlayer.GetWorldSpace()
        if kWS != None
            iWSFID = kWS.GetFormID()
        endif
        iLastTelemetryLocFID = iLocFID
        iLastTelemetryCellFID = iCellFID
        bCachedInterior = bInterior
        iCachedWSFID = iWSFID
        if !bFastSnap
            fLastTelemetrySyncRT = Utility.GetCurrentRealTime()
        endif
    endif

    int iWthrFID = iCachedWthrFID
    int iWthrClass = iCachedWthrClass
    int iLightLevel = iCachedLightLevel
    bool bRadioOn = bWasRadioOn
    int iRadioFreq = iLastRadioFreq
    if !bFastSnap
        Weather kWthr = Weather.GetCurrentWeather()
        iWthrFID = 0
        iWthrClass = 0
        if kWthr != None
            iWthrFID = kWthr.GetFormID()
            iWthrClass = kWthr.GetClassification()
        endif
        iLightLevel = kPlayer.GetLightLevel() as int
        bRadioOn = Game.IsPlayerRadioOn()
        iRadioFreq = 0
        if bRadioOn
            iRadioFreq = (Game.GetPlayerRadioFrequency() * 10.0) as int
        endif
        iCachedWthrFID = iWthrFID
        iCachedWthrClass = iWthrClass
        iCachedLightLevel = iLightLevel
    endif

    int iPlayerHP = iLastPlayerHP
    if iPlayerHP <= 0
        iPlayerHP = 100
    endif
    int iPlayerRads = iLastPlayerRads
    bool bPlayerCombat = bPlayerCombatFast
    bool bPlayerSneak = false
    bool bPlayerPA = bWasInPowerArmor
    bool bPlayerEncumb = bWasOverEncumbered
    bool bPlayerTresp = bWasTrespassing
    int iWeapFID = iCachedPlayerWeapFID
    if !bFastSnap
        iPlayerHP = (kPlayer.GetValuePercentage(Game.GetHealthAV()) * 100.0) as int
        iPlayerRads = GetPlayerRads(kPlayer)
        bPlayerSneak = kPlayer.IsSneaking()
        bPlayerPA = kPlayer.IsInPowerArmor()
        bPlayerEncumb = kPlayer.IsOverEncumbered()
        bPlayerTresp = kPlayer.IsTrespassing()
        iWeapFID = 0
        Weapon kWeap = kPlayer.GetEquippedWeapon()
        if kWeap != None
            iWeapFID = kWeap.GetFormID()
        endif
        iCachedPlayerWeapFID = iWeapFID
    endif

    int iLucyHP = 100
    bool bLucyCombat = bLucyCombatFast
    bool bLucyBleed = bWasBleedingOut
    int iLucyDistM = iCachedLucyDistM
    bool bRecruited = bCachedLucyActive
    if !bFastSnap || !bRecruited
        bRecruited = IsLucyRecruited()
        bCachedLucyActive = bRecruited
    endif
    int iAffinity = iCachedLucyAffinity
    if !bFastSnap
        iAffinity = 250
        if GlobAffinity != None
            iAffinity = GlobAffinity.GetValue() as int
        endif
        iCachedLucyAffinity = iAffinity
    endif
    string sStance = "following"
    if !bRecruited
        sStance = "unrecruited_v111"
    elseif GlobWaitMode != None && GlobWaitMode.GetValue() >= 1.5
        sStance = "waiting_sanctuary"
    elseif GlobWaitMode != None && GlobWaitMode.GetValue() >= 0.5
        sStance = "waiting"
    endif
    int iLucyWeapFID = iCachedLucyWeapFID
    if LucyRef != None && !bFastSnap
        iLucyHP = (LucyRef.GetValuePercentage(Game.GetHealthAV()) * 100.0) as int
        bLucyBleed = LucyRef.IsBleedingOut()
        iLucyDistM = (kPlayer.GetDistance(LucyRef) * 0.01428) as int
        iCachedLucyDistM = iLucyDistM
        Weapon kLW = LucyRef.GetEquippedWeapon()
        if kLW != None
            iLucyWeapFID = kLW.GetFormID()
        else
            iLucyWeapFID = 0
        endif
        iCachedLucyWeapFID = iLucyWeapFID
    endif

    string sNearby = ""
    if bFastSnap
        if asEventName == "combat_kill" && iLastKilledEnemyFID != 0
            sNearby = "{\"base_fid\":" + iLastKilledEnemyFID + ",\"race_fid\":" + iLastKilledEnemyRaceFID + ",\"faction\":\"" + sLastKilledEnemyFaction + "\",\"power_armor\":" + BoolToJson(bLastKilledEnemyPA) + ",\"weap_fid\":" + iLastKilledEnemyWeapFID + ",\"dist_m\":8,\"dead\":true,\"in_combat\":false,\"hostile\":true,\"teammate\":false}"
            kLastKilledEnemy = None
        elseif asEventName == "combat_kill" || asEventName == "combat_taunt" || asEventName == "combat_start"
            Actor kFastAct1 = None
            if asEventName == "combat_kill" && kLastKilledEnemy != None
                kFastAct1 = kLastKilledEnemy
                kLastKilledEnemy = None
            endif
            if kFastAct1 == None
                kFastAct1 = kPlayer.GetCombatTarget()
            endif
            if kFastAct1 == None && LucyRef != None
                kFastAct1 = LucyRef.GetCombatTarget()
            endif
            sNearby = BuildActorJson(kPlayer, kFastAct1)
        endif
    else
        Actor kAct1 = None
        if asEventName == "combat_kill" && kLastKilledEnemy != None
            kAct1 = kLastKilledEnemy
            kLastKilledEnemy = None
        else
            kAct1 = kPlayer.GetCombatTarget()
            if kAct1 == None && LucyRef != None
                kAct1 = LucyRef.GetCombatTarget()
            endif
        endif
        Actor kAct2 = None
        Actor kAct3 = None
        Actor kAct4 = None
        int iTry = 0
        while iTry < 10
            Actor kCand = Game.FindRandomActorFromRef(kPlayer, 1800.0)
            if kCand != None && kCand != kPlayer && kCand != LucyRef && kCand != kAct1 && kCand != kAct2 && kCand != kAct3 && kCand != kAct4
                if kAct1 == None
                    kAct1 = kCand
                elseif kAct2 == None
                    kAct2 = kCand
                elseif kAct3 == None
                    kAct3 = kCand
                elseif kAct4 == None
                    kAct4 = kCand
                endif
            endif
            iTry += 1
        endwhile

        string sA1 = BuildActorJson(kPlayer, kAct1)
        if sA1 != ""
            sNearby = sA1
        endif
        string sA2 = BuildActorJson(kPlayer, kAct2)
        if sA2 != ""
            if sNearby != ""
                sNearby = sNearby + "," + sA2
            else
                sNearby = sA2
            endif
        endif
        string sA3 = BuildActorJson(kPlayer, kAct3)
        if sA3 != ""
            if sNearby != ""
                sNearby = sNearby + "," + sA3
            else
                sNearby = sA3
            endif
        endif
        string sA4 = BuildActorJson(kPlayer, kAct4)
        if sA4 != ""
            if sNearby != ""
                sNearby = sNearby + "," + sA4
            else
                sNearby = sA4
            endif
        endif
        bHasCachedWorldMeta = true
    endif

    string sStoryFlags = BuildStoryFlagsJson(kPlayer, LucyRef)
    string sPlayerJson = "{\"hp\":" + iPlayerHP + ",\"rads\":" + iPlayerRads + ",\"in_combat\":" + BoolToJson(bPlayerCombat) + ",\"sneaking\":" + BoolToJson(bPlayerSneak) + ",\"in_power_armor\":" + BoolToJson(bPlayerPA) + ",\"overencumbered\":" + BoolToJson(bPlayerEncumb) + ",\"trespassing\":" + BoolToJson(bPlayerTresp) + ",\"weapon_fid\":" + iWeapFID + ",\"gear_fid\":" + iLastPlayerGearFID + ",\"gear_kind\":\"" + sLastPlayerGearKind + "\",\"pickup_fid\":" + iLastPlayerPickupFID + ",\"pickup_kind\":\"" + sLastPlayerPickupKind + "\",\"dropped_fid\":" + iLastDroppedItemFID + ",\"furn_fid\":" + iLastFurnitureFID + ",\"sleep_hours\":" + iLastSleepWaitHours + "}"
    string sCompJson = "{\"hp\":" + iLucyHP + ",\"in_combat\":" + BoolToJson(bLucyCombat) + ",\"bleedout\":" + BoolToJson(bLucyBleed) + ",\"distance_m\":" + iLucyDistM + ",\"recruited\":" + BoolToJson(bRecruited) + ",\"affinity\":" + iAffinity + ",\"weapon_fid\":" + iLucyWeapFID + ",\"given_fid\":" + iLastGivenItemFID + ",\"given_kind\":\"" + sLastGivenItemKind + "\",\"stance\":\"" + sStance + "\"}"
    string sCombatMeta = "\"killer_role\":\"" + sLastKillerRole + "\",\"killer_fid\":" + iLastKillerFID + ",\"killed_fid\":" + iLastKilledEnemyFID + ",\"killed_race_fid\":" + iLastKilledEnemyRaceFID + ",\"killed_faction\":\"" + sLastKilledEnemyFaction + "\",\"killed_pa\":" + BoolToJson(bLastKilledEnemyPA) + ",\"killed_weap_fid\":" + iLastKilledEnemyWeapFID

    if asEventName == "companion_item_given"
        iLastGivenItemFID = 0
        sLastGivenItemKind = ""
    elseif asEventName == "player_pickup"
        iLastPlayerPickupFID = 0
        sLastPlayerPickupKind = ""
    elseif asEventName == "player_gear_changed"
        iLastPlayerGearFID = 0
        sLastPlayerGearKind = ""
    elseif asEventName == "player_drop_item"
        iLastDroppedItemFID = 0
    endif

    float fEmitRT = Utility.GetCurrentRealTime()
    fLastSnapshotEmitRT = fEmitRT
    int iPapyrusMs = 0
    if fLastEvDetectRT > 0.0 && fEmitRT >= fLastEvDetectRT && (fEmitRT - fLastEvDetectRT) < 60.0
        iPapyrusMs = ((fEmitRT - fLastEvDetectRT) * 1000.0) as int
    endif
    string sEvSrcOut = sLastEvSrc
    if sEvSrcOut == ""
        sEvSrcOut = asEventName
    endif
    bool bLucyTalkNow = (LucyRef != None && LucyRef.IsTalking())
    bool bVanillaBusyNow = bLastVanillaBusy
    if !bFastSnap
        bVanillaBusyNow = IsVanillaDialogueActive(kPlayer, LucyRef)
    endif
    float fEvRtOut = fLastEvDetectRT
    if fEvRtOut <= 0.0
        fEvRtOut = fEmitRT
    endif
    sLastEvSrc = ""
    fLastEvDetectRT = -999.0

    string sEnvShiftOut = sEnvShiftKind
    if asEventName == "environment_shift"
        sEnvShiftKind = ""
    endif

    IsDedicatedVoiceDriverActive()
    string sJson = "{\"event\":\"" + asEventName + "\",\"voiced_ingame\":" + BoolToJson(bVoicedInGame) + ",\"ack_v\":2,\"vdrv\":" + BoolToJson(bDedicatedVoiceDriverOn) + ",\"ev_src\":\"" + sEvSrcOut + "\",\"env_shift_kind\":\"" + sEnvShiftOut + "\",\"ev_rt\":" + fEvRtOut + ",\"emit_rt\":" + fEmitRT + ",\"papyrus_ms\":" + iPapyrusMs + ",\"lucy_talking\":" + BoolToJson(bLucyTalkNow) + ",\"vanilla_busy\":" + BoolToJson(bVanillaBusyNow) + ",\"in_menu\":" + BoolToJson(Utility.IsInMenuMode()) + ",\"game_hour\":\"" + sGameHour + "\",\"loc_fid\":" + iLocFID + ",\"loc_cleared\":" + BoolToJson(bLocCleared) + ",\"cell_fid\":" + iCellFID + ",\"ws_fid\":" + iWSFID + ",\"interior\":" + BoolToJson(bInterior) + ",\"light_level\":" + iLightLevel + ",\"radio_on\":" + BoolToJson(bRadioOn) + ",\"radio_freq\":" + iRadioFreq + ",\"weather_fid\":" + iWthrFID + ",\"weather_class\":" + iWthrClass + "," + sCombatMeta + ",\"story_flags\":" + sStoryFlags + ",\"player\":" + sPlayerJson + ",\"companion\":" + sCompJson + ",\"nearby_raw\":[" + sNearby + "]}"

    Debug.OpenUserLog("LucyCompanionBridge")
    Debug.TraceUser("LucyCompanionBridge", "[LUCY_SNAPSHOT] " + sJson)
    if asEventName != "telemetry_sync"
        ScheduleLipSyncPulses()
    endif
    if asEventName == "open_chat" || asEventName == "what_do_you_think" || asEventName == "campfire"
        iLipPulseCount = 2
        bAltLipSlot = false
        fLastLipEndRT = Utility.GetCurrentRealTime()
        if LucyRef != None
            UpdateGentleSpeechLookAt(LucyRef, kPlayer)
        endif
    endif
EndFunction

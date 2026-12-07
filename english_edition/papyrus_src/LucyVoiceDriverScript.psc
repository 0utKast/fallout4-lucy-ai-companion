Scriptname LucyVoiceDriverScript extends Quest

Actor LucyCachedRef = None
Topic LipDynamicCached = None
Topic LipShortCached = None
Topic LipLongCached = None
Topic LipAltCached = None
Topic LipStopCached = None

int iTimerVoice = 1
int iLipSlotIndex = 0
bool bWasAISpeaking = false
bool bOurSayStarted = false
bool bSayAckLogged = false
int iOurSaySeq = 0
float fLastOurSayCallRT = -999.0
float fLastLipEndRT = -999.0
bool bLookAtActive = false
float fLastLookAtStartRT = -999.0
bool bRestraintSanitized = false
bool bWasInMenu = false
float fLastSafeCheckRT = -999.0
bool bSafeCached = false
string sCachedBlockReason = ""
string sLastBlockState = ""
float fLastBlockEmitRT = -999.0
bool bPendingLoadUnstick = false
float fVanillaTalkStartRT = -999.0
float fLastUnstickRT = -999.0

Actor Function GetLucyActor()
    if LucyCachedRef == None
        LucyCachedRef = Game.GetFormFromFile(0x000821, "LucyCompanionFO4.esp") as Actor
    endif
    return LucyCachedRef
EndFunction

Function EmitVoiceState(string asState, float afNow)
    if asState == ""
        return
    endif
    if asState != sLastBlockState || fLastBlockEmitRT <= 0.0 || afNow < fLastBlockEmitRT || (afNow - fLastBlockEmitRT) >= 1.5
        sLastBlockState = asState
        fLastBlockEmitRT = afNow
        Debug.OpenUserLog("LucyCompanionBridge")
        Debug.TraceUser("LucyCompanionBridge", "[LUCY_VOICE_STATE] state=" + asState + " rt=" + afNow)
    endif
EndFunction

bool Function IsInSpeechRange(Actor akComp, Actor akPlayer, float afMaxDist)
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

string Function ComputeSafetyBlockReason(Actor akComp, Actor akPlayer)
    if akComp == None || akPlayer == None
        return "null_actor"
    endif
    if akComp.IsDead()
        return "dead"
    endif
    if akComp.IsBleedingOut()
        return "bleedout"
    endif
    if akComp.IsInDialogueWithPlayer()
        return "lucy_dialogue"
    endif
    Actor kDT = akPlayer.GetDialogueTarget()
    if kDT != None && kDT.IsInDialogueWithPlayer()
        return "player_dialogue"
    endif
    bool bCombatNow = akPlayer.IsInCombat() || akComp.IsInCombat()
    if !bCombatNow && akPlayer.IsInScene() && akPlayer.IsTalking()
        return "player_scene"
    endif
    if !IsInSpeechRange(akComp, akPlayer, 3200.0)
        return "out_of_range"
    endif
    return ""
EndFunction

Function ClearLookAtIfActive(Actor akComp)
    if akComp != None
        if !bRestraintSanitized || bLookAtActive || fLastLookAtStartRT > 0.0
            akComp.SetRestrained(false)
            bRestraintSanitized = true
        endif
        if bLookAtActive || fLastLookAtStartRT > 0.0
            akComp.ClearLookAt()
        endif
    endif
    bLookAtActive = false
    fLastLookAtStartRT = -999.0
EndFunction

Function UpdateGentleLookAt(Actor akComp, Actor akPlayer)
    if akComp == None || akPlayer == None
        return
    endif
    if akComp.IsDead() || akComp.IsBleedingOut() || akComp.IsInDialogueWithPlayer() || akComp.IsInCombat() || akPlayer.IsInCombat() || akComp.GetCombatState() != 0
        ClearLookAtIfActive(akComp)
        return
    endif
    if !IsInSpeechRange(akComp, akPlayer, 650.0) || akPlayer.IsSprinting()
        ClearLookAtIfActive(akComp)
        return
    endif
    akComp.SetRestrained(false)
    float fPlayerHeadingToComp = Math.Abs(akPlayer.GetHeadingAngle(akComp))
    float fAbsCompHeading = Math.Abs(akComp.GetHeadingAngle(akPlayer))
    float fNow = Utility.GetCurrentRealTime()
    if fAbsCompHeading <= 105.0 || fPlayerHeadingToComp <= 80.0
        if !bLookAtActive || fLastLookAtStartRT <= 0.0 || fNow < fLastLookAtStartRT || (fNow - fLastLookAtStartRT) >= 4.0
            akComp.SetHeadTracking(true)
            akComp.SetLookAt(akPlayer, false)
            bLookAtActive = true
            fLastLookAtStartRT = fNow
        endif
    elseif bLookAtActive
        akComp.ClearLookAt()
        bLookAtActive = false
        fLastLookAtStartRT = -999.0
    endif
EndFunction

Function TriggerSaySlot(Actor akComp)
    if akComp == None
        return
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
        bSayAckLogged = false
        fLastOurSayCallRT = Utility.GetCurrentRealTime()
        iOurSaySeq += 1
        akComp.Say(kChosen, None, false, None)
    endif
EndFunction

Function FlushStuckTalking(Actor akComp, float afNow)
    if akComp == None
        return
    endif
    if fLastUnstickRT > 0.0 && afNow >= fLastUnstickRT && (afNow - fLastUnstickRT) < 4.0
        return
    endif
    if LipStopCached == None
        LipStopCached = Game.GetFormFromFile(0x0008E4, "LucyCompanionFO4.esp") as Topic
    endif
    if LipStopCached != None
        fLastUnstickRT = afNow
        fVanillaTalkStartRT = -999.0
        bWasAISpeaking = false
        bOurSayStarted = false
        bSayAckLogged = false
        sLastBlockState = ""
        akComp.Say(LipStopCached, None, false, None)
        Debug.OpenUserLog("LucyCompanionBridge")
        Debug.TraceUser("LucyCompanionBridge", "[LUCY_VOICE_STATE] state=unstick_talking rt=" + afNow)
    endif
EndFunction

Function PollVoiceDriver(Actor akPlayer, Actor akComp)
    if akPlayer == None || akComp == None
        return
    endif
    float fNow = Utility.GetCurrentRealTime()
    if Utility.IsInMenuMode()
        bWasInMenu = true
        ClearLookAtIfActive(akComp)
        bWasAISpeaking = false
        bOurSayStarted = false
        bSayAckLogged = false
        fVanillaTalkStartRT = -999.0
        fLastSafeCheckRT = -999.0
        EmitVoiceState("in_menu", fNow)
        return
    endif
    if bWasInMenu
        bWasInMenu = false
        fLastSafeCheckRT = -999.0
        EmitVoiceState("menu_exit", fNow)
    endif
    if akComp.IsInDialogueWithPlayer()
        ClearLookAtIfActive(akComp)
        bWasAISpeaking = false
        bOurSayStarted = false
        bSayAckLogged = false
        fVanillaTalkStartRT = -999.0
        bSafeCached = false
        fLastSafeCheckRT = -999.0
        EmitVoiceState("lucy_dialogue", fNow)
        return
    endif
    if fLastSafeCheckRT <= 0.0 || fNow < fLastSafeCheckRT || (fNow - fLastSafeCheckRT) >= 1.0
        fLastSafeCheckRT = fNow
        sCachedBlockReason = ComputeSafetyBlockReason(akComp, akPlayer)
        bSafeCached = (sCachedBlockReason == "")
    endif
    if !bSafeCached
        ClearLookAtIfActive(akComp)
        bWasAISpeaking = false
        bOurSayStarted = false
        bSayAckLogged = false
        fVanillaTalkStartRT = -999.0
        EmitVoiceState(sCachedBlockReason, fNow)
        return
    endif
    if bLookAtActive || fLastLookAtStartRT > 0.0
        if akComp.IsInCombat() || akPlayer.IsInCombat() || akComp.GetCombatState() != 0
            ClearLookAtIfActive(akComp)
        endif
    endif
    if bPendingLoadUnstick
        if !akComp.Is3DLoaded()
            return
        endif
        bPendingLoadUnstick = false
        if akComp.IsTalking() && !akComp.IsInDialogueWithPlayer() && !akComp.IsInScene() && !akPlayer.IsInScene()
            FlushStuckTalking(akComp, fNow)
            return
        endif
    endif
    if akComp.IsTalking()
        if bOurSayStarted && fLastOurSayCallRT > 0.0 && fNow >= fLastOurSayCallRT
            float fElapsedSay = fNow - fLastOurSayCallRT
            if fElapsedSay >= 15.0
                FlushStuckTalking(akComp, fNow)
                return
            elseif fElapsedSay >= 0.26 && (bWasAISpeaking || fElapsedSay <= 4.50)
                if !bSayAckLogged
                    bSayAckLogged = true
                    Debug.OpenUserLog("LucyCompanionBridge")
                    Debug.TraceUser("LucyCompanionBridge", "[LUCY_SAY_ACK] slot=" + iLipSlotIndex + " seq=" + iOurSaySeq + " drv=2 rt=" + fNow)
                endif
                bWasAISpeaking = true
                sLastBlockState = ""
                fVanillaTalkStartRT = -999.0
                UpdateGentleLookAt(akComp, akPlayer)
            endif
        else
            if fVanillaTalkStartRT <= 0.0 || fNow < fVanillaTalkStartRT
                fVanillaTalkStartRT = fNow
            endif
            if !akComp.IsInDialogueWithPlayer() && !akComp.IsInScene() && !akPlayer.IsInScene() && (fNow - fVanillaTalkStartRT) >= 8.0
                FlushStuckTalking(akComp, fNow)
            else
                EmitVoiceState("vanilla_talking", fNow)
            endif
        endif
        return
    endif
    fVanillaTalkStartRT = -999.0
    if bOurSayStarted && fLastOurSayCallRT > 0.0 && fNow >= fLastOurSayCallRT && (fNow - fLastOurSayCallRT) < 0.22
        return
    endif
    sLastBlockState = ""
    bOurSayStarted = false
    if bWasAISpeaking
        bWasAISpeaking = false
        bSayAckLogged = false
        fLastLipEndRT = fNow
    endif
    if fLastLipEndRT > 0.0 && fNow >= fLastLipEndRT && (fNow - fLastLipEndRT) < 2.2
        TriggerSaySlot(akComp)
        return
    endif
    ClearLookAtIfActive(akComp)
    TriggerSaySlot(akComp)
EndFunction

Event OnQuestInit()
    Debug.OpenUserLog("LucyCompanionBridge")
    Debug.TraceUser("LucyCompanionBridge", "[LUCY_VOICE_STATE] state=driver_ready drv=2 rt=" + Utility.GetCurrentRealTime())
    Actor kP = Game.GetPlayer()
    if kP != None
        RegisterForRemoteEvent(kP, "OnPlayerLoadGame")
    endif
    StartTimer(0.12, iTimerVoice)
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
    bWasInMenu = false
    bWasAISpeaking = false
    bOurSayStarted = false
    bSayAckLogged = false
    fLastSafeCheckRT = -999.0
    bSafeCached = false
    sCachedBlockReason = ""
    sLastBlockState = ""
    fLastBlockEmitRT = -999.0
    bPendingLoadUnstick = true
    fVanillaTalkStartRT = -999.0
    fLastUnstickRT = -999.0
    Debug.OpenUserLog("LucyCompanionBridge")
    Debug.TraceUser("LucyCompanionBridge", "[LUCY_VOICE_STATE] state=driver_ready drv=2 rt=" + Utility.GetCurrentRealTime())
    StartTimer(0.10, iTimerVoice)
EndEvent

Event OnTimer(int aiTimerID)
    if aiTimerID == iTimerVoice
        Actor kPlayer = Game.GetPlayer()
        Actor kLucy = GetLucyActor()
        if kPlayer != None && kLucy != None
            PollVoiceDriver(kPlayer, kLucy)
        endif
        if bWasAISpeaking
            StartTimer(0.10, iTimerVoice)
        elseif bOurSayStarted
            StartTimer(0.09, iTimerVoice)
        else
            StartTimer(0.14, iTimerVoice)
        endif
    endif
EndEvent

Scriptname LucyActorScript extends Actor

Quest Property LucyQuest Auto

Event OnLoad()
    Self.IgnoreFriendlyHits(true)
    Actor kPlFF = Game.GetPlayer()
    Perk kNoFF = Game.GetFormFromFile(0x000881, "LucyCompanionFO4.esp") as Perk
    if kPlFF != None && kNoFF != None && !kPlFF.HasPerk(kNoFF)
        kPlFF.AddPerk(kNoFF, false)
    endif
    Perk kNoPlDmg = Game.GetFormFromFile(0x000882, "LucyCompanionFO4.esp") as Perk
    if kNoPlDmg != None && !Self.HasPerk(kNoPlDmg)
        Self.AddPerk(kNoPlDmg, false)
    endif
EndEvent

Event OnActivate(ObjectReference akActionRef)
    if akActionRef == Game.GetPlayer()
        LucyCompanionSensorScript kSensor = LucyQuest as LucyCompanionSensorScript
        if Self.IsBleedingOut()
            if kSensor != None
                kSensor.OnLucyBleedoutActivated()
            endif
            return
        endif
        if !Self.IsInCombat() && kSensor != None
            kSensor.OnLucyActivated()
        endif
    endif
EndEvent

Event OnCombatStateChanged(Actor akTarget, int aeCombatState)
    Actor kPlayer = Game.GetPlayer()
    Self.IgnoreFriendlyHits(true)
    if akTarget == kPlayer || Self.GetCombatTarget() == kPlayer || Self.IsHostileToActor(kPlayer)
        Self.StopCombat()
        Self.StopCombatAlarm()
        return
    endif
EndEvent

Event OnEnterBleedout()
    Self.IgnoreFriendlyHits(true)
    LucyCompanionSensorScript kSensor = LucyQuest as LucyCompanionSensorScript
    if kSensor != None
        kSensor.NotifyLucyEnteredBleedout()
    endif
EndEvent

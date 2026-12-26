using UnrealBuildTool;

public class PriorSquadTarget : TargetRules
{
	public PriorSquadTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PriorSquad");
	}
}

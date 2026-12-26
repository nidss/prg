using UnrealBuildTool;

public class PriorSquad : ModuleRules
{
	public PriorSquad(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "Json", "RenderCore", "RHI" });
	}
}
